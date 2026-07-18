"""
Single shared loader for body_shape_rules.yaml — classifier.py,
measurements.py, and segmentation.py all read from here so the YAML is
parsed once per process and there's exactly one place that knows the file
path.
"""
import os
from functools import lru_cache

import yaml

RULES_PATH = os.path.join(os.path.dirname(__file__), "body_shape_rules.yaml")


@lru_cache(maxsize=1)
def load_rules() -> dict:
    with open(RULES_PATH) as f:
        return yaml.safe_load(f)
