"""Score a repaired building with the stored trees, using the standard library only."""

import json
import math
from pathlib import Path

from .records import NAMES

DATA = Path(__file__).parent / "data"


def load(path=DATA / "model.json"):
    model = json.loads(Path(path).read_text())
    if tuple(model["names"]) != NAMES:
        raise ValueError("the stored model doesn't match this version of the features")
    return model


def risk(model, x):
    """Each node is [feature, threshold, left, right] and each leaf is [value]."""
    z = model["start"]
    for tree in model["trees"]:
        node = tree[0]
        while len(node) > 1:
            node = tree[node[2] if x[node[0]] <= node[1] else node[3]]
        z += node[0]
    return 1 / (1 + math.exp(-z))
