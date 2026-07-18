import os
from functools import lru_cache

import yaml

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "ranking_weights.yaml")


@lru_cache(maxsize=1)
def load_config() -> dict:
    with open(CONFIG_PATH) as f:
        return yaml.safe_load(f)
