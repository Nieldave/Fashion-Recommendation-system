"""
Skin tone detection: face detection -> cheek region sampling -> LAB color
space -> rule-based warm/cool/neutral classification.

Pipeline:
    image bytes -> RGB array -> MediaPipe Face Detector (BlazeFace)
                             -> locate two cheek sample patches from the
                                detector's eye/mouth keypoints
                             -> average RGB of both patches
                             -> convert to CIE LAB
                             -> classify undertone from the a*/b* balance

Honest limitation, stated plainly (same spirit as the body-shape
classifier): undertone estimation from a single photo is inherently
sensitive to lighting, white balance, and camera color processing — even
professional colorists sometimes disagree on cool vs. neutral vs. warm
for the same person under different light. This is a genuine best-effort
rule-based estimate, not a lab-grade measurement. The thresholds live in
skin_tone_rules.yaml specifically so they can be tuned against real
correction data later, the same upgrade path as body shape's
body_shape_feedback table.

Raises SkinToneDetectionError when no face can be found — the router
surfaces this as a 422 asking for a clearer, front-facing photo, exactly
like the body-shape pipeline does when no person is detected. A photo
that fails BOTH checks (no person, no face) is not a usable photo, full
stop — the app should never fall back to guessing.
"""
import os
from dataclasses import dataclass

import numpy as np
import mediapipe as mp
from mediapipe.tasks.python import vision as mp_vision
from mediapipe.tasks.python.core.base_options import BaseOptions

from app.core.config import settings
from app.services.vision.skin_tone_config import load_skin_tone_rules


class SkinToneDetectionError(Exception):
    """Raised when no face can be found — surfaced as a 422 asking for a clearer photo."""


@dataclass
class SkinToneResult:
    skin_tone: str          # "warm" | "cool" | "neutral"
    confidence: float        # 0-1, margin-based — same style as the body-shape classifier
    lab: tuple[float, float, float]  # (L, a, b) — kept for logging/debugging


_detector = None


def _get_detector() -> mp_vision.FaceDetector:
    global _detector
    if _detector is None:
        model_path = settings.FACE_DETECTOR_MODEL_PATH
        if not os.path.exists(model_path):
            raise SkinToneDetectionError(
                f"Face detector model not found at {model_path}. "
                "Run scripts/download_models.sh first (see models/README.md)."
            )
        options = mp_vision.FaceDetectorOptions(
            base_options=BaseOptions(model_asset_path=model_path),
            running_mode=mp_vision.RunningMode.IMAGE,
            min_detection_confidence=0.5,
        )
        _detector = mp_vision.FaceDetector.create_from_options(options)
    return _detector


def _srgb_to_lab(rgb: np.ndarray) -> tuple[float, float, float]:
    """Standard sRGB (0-255) -> CIE LAB (D65 illuminant) conversion."""
    srgb = rgb / 255.0
    linear = np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)
    r, g, b = linear

    # sRGB -> XYZ (D65)
    x = r * 0.4124 + g * 0.3576 + b * 0.1805
    y = r * 0.2126 + g * 0.7152 + b * 0.0722
    z = r * 0.0193 + g * 0.1192 + b * 0.9505

    # Normalize by the D65 white point, then XYZ -> LAB
    xn, yn, zn = x / 0.95047, y / 1.00000, z / 1.08883

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else (7.787 * t) + (16 / 116)

    fx, fy, fz = f(xn), f(yn), f(zn)
    L = (116 * fy) - 16
    a = 500 * (fx - fy)
    b_ = 200 * (fy - fz)
    return float(L), float(a), float(b_)


def _sample_cheek_patches(image_rgb: np.ndarray, detection) -> np.ndarray:
    """
    Returns a flat array of pixel RGB values from small patches on both
    cheeks, located from the detector's eye/mouth keypoints — avoids
    sampling eyes, eyebrows, lips, and nostril shadow, which would all
    skew the color average.
    """
    h, w = image_rgb.shape[:2]
    keypoints = detection.keypoints  # [right_eye, left_eye, nose_tip, mouth_center, right_ear, left_ear]
    if not keypoints or len(keypoints) < 4:
        raise SkinToneDetectionError("Face detected but landmarks were unclear — try a clearer, front-facing photo")

    right_eye = np.array([keypoints[0].x * w, keypoints[0].y * h])
    left_eye = np.array([keypoints[1].x * w, keypoints[1].y * h])
    mouth = np.array([keypoints[3].x * w, keypoints[3].y * h])

    patch_half = max(3, int(0.03 * w))  # scale sample size to image resolution

    def patch_around(point):
        cx, cy = int(point[0]), int(point[1])
        y0, y1 = max(0, cy - patch_half), min(h, cy + patch_half)
        x0, x1 = max(0, cx - patch_half), min(w, cx + patch_half)
        return image_rgb[y0:y1, x0:x1].reshape(-1, 3)

    # Cheek points: roughly halfway between each eye and the mouth,
    # horizontally — this lands on the cheek, not the nose bridge.
    right_cheek_point = right_eye + 0.6 * (mouth - right_eye)
    left_cheek_point = left_eye + 0.6 * (mouth - left_eye)

    patches = np.vstack([patch_around(right_cheek_point), patch_around(left_cheek_point)])
    if patches.size == 0:
        raise SkinToneDetectionError("Could not sample skin color from this photo — try better, even lighting")
    return patches


def classify_undertone(lab: tuple[float, float, float]) -> SkinToneResult:
    L, a, b = lab
    rules = load_skin_tone_rules()
    warm_threshold = rules["warm_b_minus_a_threshold"]
    cool_threshold = rules["cool_a_minus_b_threshold"]

    diff = b - a  # positive -> more yellow than red -> warm; negative -> more red/blue -> cool

    if diff >= warm_threshold:
        tone = "warm"
        margin = diff - warm_threshold
    elif -diff >= cool_threshold:
        tone = "cool"
        margin = -diff - cool_threshold
    else:
        tone = "neutral"
        margin = min(warm_threshold - diff, cool_threshold + diff)

    # Confidence: how far past the decision boundary, normalized — same
    # "margin, not absolute distance" philosophy as the body-shape classifier.
    confidence = round(min(1.0, 0.5 + margin / 20.0), 4)
    return SkinToneResult(skin_tone=tone, confidence=confidence, lab=lab)


def detect_skin_tone(image_rgb: np.ndarray) -> SkinToneResult:
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=image_rgb)
    result = _get_detector().detect(mp_image)

    if not result.detections:
        raise SkinToneDetectionError(
            "No face detected — please provide a clear, front-facing photo of a person"
        )

    patches = _sample_cheek_patches(image_rgb, result.detections[0])
    mean_rgb = patches.mean(axis=0)
    lab = _srgb_to_lab(mean_rgb)
    return classify_undertone(lab)
