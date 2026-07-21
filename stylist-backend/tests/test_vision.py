"""
Unit tests for the vision pipeline's pure-logic pieces: the classifier and
mask smoothing. Deliberately NOT testing segmentation.py/pose.py's actual
MediaPipe calls here — those need the downloaded .task/.tflite model
files (see models/README.md), which isn't something a test suite should
require just to run. Router-level tests (test_profile.py) cover the
photo-upload endpoint with the vision pipeline mocked instead.
"""
import numpy as np

from app.services.vision.classifier import classify
from app.services.vision.measurements import BodyMeasurements
from app.services.vision.segmentation import _smooth_mask
from app.services.vision.skin_tone import _srgb_to_lab, classify_undertone


def _measurements(shoulder_to_hip, waist_to_hip, waist_to_shoulder):
    return BodyMeasurements(
        shoulder_width_px=100, waist_width_px=100, hip_width_px=100,
        shoulder_to_hip=shoulder_to_hip, waist_to_hip=waist_to_hip, waist_to_shoulder=waist_to_shoulder,
    )


def test_classify_exact_hourglass_reference():
    result = classify(_measurements(1.00, 0.75, 0.75))
    assert result.body_shape == "hourglass"
    assert result.confidence == 1.0


def test_classify_exact_pear_reference():
    result = classify(_measurements(0.85, 0.88, 1.03))
    assert result.body_shape == "pear"
    assert result.confidence == 1.0


def test_classify_exact_inverted_triangle_reference():
    result = classify(_measurements(1.20, 0.85, 0.70))
    assert result.body_shape == "inverted_triangle"
    assert result.confidence == 1.0


def test_classify_exact_apple_reference():
    result = classify(_measurements(1.05, 1.00, 0.95))
    assert result.body_shape == "apple"
    assert result.confidence == 1.0


def test_classify_exact_rectangle_reference():
    result = classify(_measurements(1.00, 0.95, 0.95))
    assert result.body_shape == "rectangle"
    assert result.confidence == 1.0


def test_classify_ambiguous_case_has_lower_confidence():
    # Roughly halfway between apple and rectangle reference vectors
    result = classify(_measurements(1.02, 0.975, 0.95))
    assert result.confidence < 1.0
    assert result.confidence > 0.4  # still meaningfully above a coin-flip-ish floor


def test_classify_all_scores_sum_to_one():
    result = classify(_measurements(1.00, 0.75, 0.75))
    assert abs(sum(result.all_scores.values()) - 1.0) < 0.001


def test_classify_confidence_bounded_zero_to_one():
    for sh, wh, ws in [(1.5, 0.3, 0.2), (0.5, 1.5, 3.0), (1.0, 1.0, 1.0)]:
        result = classify(_measurements(sh, wh, ws))
        assert 0.0 <= result.confidence <= 1.0


def test_mask_smoothing_removes_small_speck():
    mask = np.zeros((100, 100), dtype=bool)
    mask[20:80, 30:70] = True
    mask[10, 45] = True  # isolated speck outside the main body, like a stray hair strand

    smoothed = _smooth_mask(mask)
    assert not smoothed[10, 45]
    assert smoothed[50, 50]  # main body intact


def test_mask_smoothing_fills_small_hole():
    mask = np.zeros((100, 100), dtype=bool)
    mask[20:80, 30:70] = True
    mask[50, 48] = False  # small hole, like a dark clothing fold
    mask[51, 49] = False

    smoothed = _smooth_mask(mask)
    assert smoothed[50, 48]
    assert smoothed[51, 49]


def test_mask_smoothing_never_fully_erases_a_reasonable_mask():
    mask = np.zeros((100, 100), dtype=bool)
    mask[20:80, 30:70] = True
    smoothed = _smooth_mask(mask)
    assert smoothed.any()


def test_srgb_to_lab_white_reference():
    lab = _srgb_to_lab(np.array([255.0, 255.0, 255.0]))
    assert abs(lab[0] - 100.0) < 0.5
    assert abs(lab[1]) < 0.5
    assert abs(lab[2]) < 0.5


def test_srgb_to_lab_black_reference():
    lab = _srgb_to_lab(np.array([0.0, 0.0, 0.0]))
    assert abs(lab[0]) < 0.5
    assert abs(lab[1]) < 0.5
    assert abs(lab[2]) < 0.5


def test_classify_undertone_warm():
    result = classify_undertone((60.0, -2.0, 10.0))  # b much greater than a
    assert result.skin_tone == "warm"


def test_classify_undertone_cool():
    result = classify_undertone((60.0, 5.0, -3.0))  # a much greater than b
    assert result.skin_tone == "cool"


def test_classify_undertone_neutral():
    result = classify_undertone((60.0, 1.0, 2.0))  # a and b close together
    assert result.skin_tone == "neutral"


def test_classify_undertone_confidence_bounded():
    for lab in [(60, -10, 20), (60, 10, -10), (60, 0, 0), (50, 3, 3)]:
        result = classify_undertone(lab)
        assert 0.0 <= result.confidence <= 1.0
