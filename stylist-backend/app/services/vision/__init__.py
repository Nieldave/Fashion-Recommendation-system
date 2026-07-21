"""
Body-shape and skin-tone prediction from an uploaded photo — the
orchestration layer app/routers/profile.py calls.

NOTE: this lives in __init__.py (not a sibling vision.py) deliberately —
this package used to have BOTH app/services/vision.py AND
app/services/vision/ (this directory) at the same time, which is a real
Python footgun: the package silently shadows the module of the same name,
so vision.py's contents were never actually importable at
`app.services.vision` even though nothing looked broken (it compiled, and
py_compile / import smoke-tests on app.main all passed, since none of
those exercise predict_body_shape's actual call path without a live
photo-upload request or a test that calls it directly). It was caught by
the pytest suite's onboarded_user fixture failing on
`monkeypatch.setattr(vision, "predict_body_shape", ...)` with an
AttributeError, since the function didn't exist where everything else
expected it. Keeping everything in one place (this file) makes the
collision impossible to reintroduce.

Body shape runs the real pipeline:
    image bytes -> RGB array -> segmentation.get_person_mask()  (smoothed)
                              -> pose.get_landmarks()
                              -> measurements.extract_measurements()
                              -> classifier.classify()
No random values, no placeholders — see the sibling modules in this
package for each stage.

This is CPU-bound work (MediaPipe inference), so it's run in a thread via
asyncio.to_thread rather than awaited directly — otherwise one user's
photo upload would block the whole event loop and stall every other
concurrent request on this worker.

predict_body_shape() returns BOTH the raw measurements and the
classification result, because the router persists the raw measurements
(shoulder/waist/hip widths, ratios, confidence) to body_measurement_logs
as training-data material, not just the final label.

Skin tone now also runs a real pipeline (face detection -> cheek color
sampling -> LAB -> rule classifier) — see app/services/vision/skin_tone.py.
Like body shape, it raises VisionPipelineError (surfaced as 422) when no
face can be found, rather than guessing — "ask for a proper photo of a
person" is the correct behavior for an unusable photo, not a silent
random fallback.
"""
import asyncio
import io

import numpy as np
from PIL import Image

from app.services.vision.measurements import extract_measurements, MeasurementExtractionError, BodyMeasurements
from app.services.vision.classifier import classify, ClassificationResult
from app.services.vision.skin_tone import detect_skin_tone, SkinToneDetectionError, SkinToneResult


class VisionPipelineError(Exception):
    """Raised when the photo can't be processed — surface this as a 422 to the client."""


def _decode_to_rgb(image_bytes: bytes) -> np.ndarray:
    pil_image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    return np.array(pil_image)


def _run_body_shape_pipeline(image_bytes: bytes) -> tuple[BodyMeasurements, ClassificationResult]:
    image_rgb = _decode_to_rgb(image_bytes)
    try:
        measurements = extract_measurements(image_rgb)
    except MeasurementExtractionError as exc:
        raise VisionPipelineError(str(exc)) from exc
    result = classify(measurements)
    return measurements, result


def _run_skin_tone_pipeline(image_bytes: bytes) -> SkinToneResult:
    image_rgb = _decode_to_rgb(image_bytes)
    try:
        return detect_skin_tone(image_rgb)
    except SkinToneDetectionError as exc:
        raise VisionPipelineError(str(exc)) from exc


async def predict_body_shape(image_bytes: bytes) -> tuple[BodyMeasurements, ClassificationResult]:
    """Returns (BodyMeasurements, ClassificationResult)."""
    return await asyncio.to_thread(_run_body_shape_pipeline, image_bytes)


async def predict_skin_tone(image_bytes: bytes) -> SkinToneResult:
    """Returns a SkinToneResult(skin_tone, confidence, lab)."""
    return await asyncio.to_thread(_run_skin_tone_pipeline, image_bytes)
