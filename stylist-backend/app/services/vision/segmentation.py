"""
Person segmentation (background removal).

Uses MediaPipe's Tasks API ImageSegmenter with the "selfie segmenter"
model — a lightweight model purpose-built for isolating a person from
background, which is exactly what "background removal" means here (we
never need to name what's behind the person, just cut it out).

The raw category mask is noisy at pixel level — hair strands, clothing
folds, and segmentation edge artifacts all show up as small false
positives/negatives. Before this mask is used for any width measurement,
we apply morphological opening (erode-then-dilate — strips small
false-positive specks, like a stray hair strand sticking out) followed by
closing (dilate-then-erode — fills small false-negative holes, like a
dark fold of clothing the model wasn't confident about). Kernel sizes are
config-driven (body_shape_rules.yaml), not hardcoded.

Model file setup (one-time, done by whoever runs this backend):
    See /models/README.md — run scripts/download_models.sh, or manually:
    curl -L -o models/selfie_segmenter.tflite \
      https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_segmenter/float16/latest/selfie_segmenter.tflite

This module exposes one function, get_person_mask(), so pose.py and
measurements.py don't need to know anything about MediaPipe's API surface
or the smoothing implementation.
"""
import os
import numpy as np
from scipy import ndimage
import mediapipe as mp
from mediapipe.tasks.python import vision as mp_vision
from mediapipe.tasks.python.core.base_options import BaseOptions

from app.core.config import settings
from app.services.vision.rules_config import load_rules


class SegmentationError(Exception):
    """Raised when no usable person mask can be produced from the image."""


_segmenter = None


def _get_segmenter() -> mp_vision.ImageSegmenter:
    global _segmenter
    if _segmenter is None:
        model_path = settings.SELFIE_SEGMENTER_MODEL_PATH
        if not os.path.exists(model_path):
            raise SegmentationError(
                f"Segmentation model not found at {model_path}. "
                "Run scripts/download_models.sh first (see models/README.md)."
            )
        options = mp_vision.ImageSegmenterOptions(
            base_options=BaseOptions(model_asset_path=model_path),
            running_mode=mp_vision.RunningMode.IMAGE,
            output_category_mask=True,
        )
        _segmenter = mp_vision.ImageSegmenter.create_from_options(options)
    return _segmenter


def _smooth_mask(mask: np.ndarray) -> np.ndarray:
    smoothing = load_rules()["mask_smoothing"]
    open_size = smoothing["opening_kernel_size"]
    close_size = smoothing["closing_kernel_size"]

    opened = ndimage.binary_opening(mask, structure=np.ones((open_size, open_size)))
    closed = ndimage.binary_closing(opened, structure=np.ones((close_size, close_size)))
    return closed


def get_person_mask(image_rgb: np.ndarray) -> np.ndarray:
    """
    Returns a smoothed boolean HxW mask, True where a person is present.
    Raises SegmentationError if no person region is found at all.
    """
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=image_rgb)
    result = _get_segmenter().segment(mp_image)

    category_mask = result.category_mask.numpy_view()
    # Selfie segmenter: category 0 = background, category 1 = person
    person_mask = category_mask == 1

    if not person_mask.any():
        raise SegmentationError("No person detected in the image — ask for a clearer, front-facing photo")

    smoothed = _smooth_mask(person_mask)
    if not smoothed.any():
        # Smoothing (opening) can fully erase a very small/thin mask — fall
        # back to the unsmoothed mask rather than failing outright.
        return person_mask

    return smoothed
