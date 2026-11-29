"""Built-in learning content (works offline and without API keys)."""

from __future__ import annotations

import json
import random
from functools import lru_cache
from pathlib import Path

from .. import levels as lv

_DIR = Path(__file__).parent


@lru_cache(maxsize=None)
def _load(name: str):
    return json.loads((_DIR / name).read_text(encoding="utf-8"))


def placement_questions(rng: random.Random | None = None) -> list[dict]:
    """Questions with options shuffled (answer index remapped) so the right answer moves around."""
    rng = rng or random.Random()
    out = []
    for q in _load("placement.json"):
        order = list(range(len(q["options"])))
        rng.shuffle(order)
        q2 = dict(q)
        q2["options"] = [q["options"][i] for i in order]
        q2["answer"] = order.index(q["answer"])
        out.append(q2)
    return out


def library(level: str | None = None) -> list[dict]:
    items = _load("library.json")
    if level is None:
        return list(items)
    # Closest level first.
    target = lv.level_index(level)
    return sorted(items, key=lambda t: (abs(lv.level_index(t["level"]) - target), lv.level_index(t["level"]) > target))


def speaking_prompts(level: str) -> dict:
    return _load("prompts.json")["speaking"][level]


def writing_prompts(level: str) -> list[dict]:
    return _load("prompts.json")["writing"][level]
