"""
Rule-based body shape classifier.

Approach: nearest-centroid classification in ratio space, not a chain of
if/elif thresholds. Each body shape has a reference ratio vector — loaded
from body_shape_rules.yaml, NOT hardcoded here — drawn from published
fashion/anthropometric definitions (e.g. hourglass = shoulders and hips
close to equal, waist clearly narrower than both). The input measurement
is classified as whichever shape's reference vector it's closest to
(Euclidean distance); confidence is a top-1-vs-top-2 margin (see below).

This is intentionally NOT a trained model: there's no public labeled
dataset of "hourglass"/"pear"/etc. photos to train one on, and these
shapes are themselves defined by these ratios, not learned from pixels.
This classifier is the honest MVP. To upgrade it later: the
body_shape_feedback table logs every user correction, so once you have a
few hundred rows, train a classical ML classifier (see ml/training/) on
that data and swap the body of classify() to call it instead — the
function signature (BodyMeasurements in, ClassificationResult out) stays
the same, so nothing calling this module needs to change.
"""
import math
from dataclasses import dataclass

from app.services.vision.measurements import BodyMeasurements
from app.services.vision.rules_config import load_rules


@dataclass
class ClassificationResult:
    body_shape: str
    confidence: float             # 0-1, top-1 vs top-2 margin — see classify()
    all_scores: dict[str, float]  # every shape's relative score, for logging/debugging


def _reference_ratios() -> dict[str, tuple[float, float, float]]:
    rules = load_rules()
    return {
        shape: (v["shoulder_to_hip"], v["waist_to_hip"], v["waist_to_shoulder"])
        for shape, v in rules["reference_ratios"].items()
    }


def _distance(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def classify(m: BodyMeasurements) -> ClassificationResult:
    observed = (m.shoulder_to_hip, m.waist_to_hip, m.waist_to_shoulder)
    reference_ratios = _reference_ratios()

    distances = {shape: _distance(observed, ref) for shape, ref in reference_ratios.items()}
    ranked = sorted(distances.items(), key=lambda kv: kv[1])  # (shape, distance), nearest first
    winner, d1 = ranked[0]
    _, d2 = ranked[1]

    # Confidence = how much closer the winner is than the runner-up, not an
    # absolute distance threshold. d1==0 (exact match to a reference) -> 1.0.
    # d1==d2 (genuinely ambiguous between two shapes) -> 0.5. This is
    # deliberately NOT softmax over raw distances — that was tried and
    # produced a near-uniform ~0.2-0.26 "confidence" for every case
    # regardless of how clear-cut the match was, which is not a usable signal.
    confidence = 1.0 - (d1 / (d1 + d2)) if (d1 + d2) > 0 else 1.0

    # Inverse-distance scores for all shapes, normalized to sum to 1 — useful
    # for logging/debugging (e.g. admin stats, "did we almost call this a
    # pear") but `confidence` above is the number to show the user.
    inv = {shape: 1.0 / (d + 1e-6) for shape, d in distances.items()}
    total = sum(inv.values())
    all_scores = {shape: round(v / total, 4) for shape, v in inv.items()}

    return ClassificationResult(body_shape=winner, confidence=round(confidence, 4), all_scores=all_scores)
