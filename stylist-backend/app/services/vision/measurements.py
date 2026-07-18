"""
Combines pose landmarks + the person segmentation mask into the three
measurements the classifier actually needs: shoulder width, waist width,
hip width (and the ratios between them).

Waist width isn't a pose landmark — MediaPipe Pose doesn't track a waist
point — so it's estimated as the width of the person mask at a horizontal
slice ~55% of the way from the shoulder line down to the hip line. That
"narrowest point of the mid-torso" is a standard proxy used in
silhouette-based anthropometry.
"""
from dataclasses import dataclass

import numpy as np

from app.services.vision.segmentation import get_person_mask, SegmentationError
from app.services.vision.pose import get_landmarks, PoseDetectionError, BodyLandmarks
from app.services.vision.rules_config import load_rules

# Re-exported so callers only need to import from measurements.py
__all__ = ["BodyMeasurements", "MeasurementExtractionError", "extract_measurements"]


class MeasurementExtractionError(Exception):
    """Raised when measurements can't be reliably extracted from the photo."""


@dataclass
class BodyMeasurements:
    shoulder_width_px: float
    waist_width_px: float
    hip_width_px: float
    # Ratios — scale-invariant, so they work regardless of the photo's
    # zoom/distance. These are what the classifier actually reads.
    shoulder_to_hip: float
    waist_to_hip: float
    waist_to_shoulder: float


def _waist_width_px(mask: np.ndarray, landmarks: BodyLandmarks) -> float:
    h = mask.shape[0]
    shoulder_y = (landmarks.left_shoulder[1] + landmarks.right_shoulder[1]) / 2
    hip_y = (landmarks.left_hip[1] + landmarks.right_hip[1]) / 2

    waist_slice_fraction = load_rules()["waist_slice_fraction"]
    waist_y = int(shoulder_y + waist_slice_fraction * (hip_y - shoulder_y))
    waist_y = max(0, min(h - 1, waist_y))

    row = mask[waist_y, :]
    xs = np.where(row)[0]
    if xs.size == 0:
        raise MeasurementExtractionError("Could not isolate torso width — try a plainer background")
    return float(xs.max() - xs.min())


def extract_measurements(image_rgb: np.ndarray) -> BodyMeasurements:
    try:
        landmarks = get_landmarks(image_rgb)
        mask = get_person_mask(image_rgb)
    except (PoseDetectionError, SegmentationError) as exc:
        raise MeasurementExtractionError(str(exc)) from exc

    shoulder_width_px = float(np.linalg.norm(landmarks.left_shoulder - landmarks.right_shoulder))
    hip_width_px = float(np.linalg.norm(landmarks.left_hip - landmarks.right_hip))

    if shoulder_width_px <= 0 or hip_width_px <= 0:
        raise MeasurementExtractionError("Landmark detection was too noisy — ask for a clearer photo")

    waist_width_px = _waist_width_px(mask, landmarks)

    return BodyMeasurements(
        shoulder_width_px=shoulder_width_px,
        waist_width_px=waist_width_px,
        hip_width_px=hip_width_px,
        shoulder_to_hip=shoulder_width_px / hip_width_px,
        waist_to_hip=waist_width_px / hip_width_px,
        waist_to_shoulder=waist_width_px / shoulder_width_px,
    )
