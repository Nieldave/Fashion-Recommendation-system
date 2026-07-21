import os
from functools import lru_cache

import yaml

RULES_PATH = os.path.join(os.path.dirname(__file__), "skin_tone_rules.yaml")


@lru_cache(maxsize=1)
def load_skin_tone_rules() -> dict:
    with open(RULES_PATH) as f:
        return yaml.safe_load(f)
