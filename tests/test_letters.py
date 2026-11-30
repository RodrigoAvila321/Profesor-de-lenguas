"""Professional letter examples: library integrity, online refresh, selection and highlighting."""

import json
import random

import pytest

from profesor import content
from profesor import levels as lv
from profesor.services import letters as L


def full_text(letter):
    return " ".join([letter.get("subject", ""), letter.get("greeting", "")] + [p["text"] for p in letter["paragraphs"]] + [letter.get("closing", ""), letter.get("signature", "")])


def test_library_is_valid_and_annotated():
    letters = L.bundled_letters()
    assert len(letters) >= 20
    assert len({l["id"] for l in letters}) == len(letters)
    for letter in letters:
        assert letter["category"] in L.CATEGORIES
        assert letter["level"] in lv.LEVELS
        assert letter["title"] and letter["context"] and letter["context_es"]
        assert all(p["role"] and p["text"] for p in letter["paragraphs"])
        assert len(letter["phrases"]) >= 4
        for ph in letter["phrases"]:
            assert ph["phrase"] in full_text(letter), (letter["id"], ph["phrase"])
            for key in ("meaning", "why", "meaning_es", "why_es"):
                assert ph[key].strip(), (letter["id"], ph["phrase"], key)


def test_every_writing_task_has_examples_of_its_type():
    cats = {l["category"] for l in L.bundled_letters()}
    for level in lv.LEVELS:
        for task in content.writing_prompts(level):
            assert task["category"] in cats, task["task"]


def test_every_category_belongs_to_a_group():
    assert set(L.GROUP_OF) == set(L.CATEGORIES)


def test_new_example_never_repeats_until_exhausted():
    letters = L.bundled_letters()
    seen: set[str] = set()
    rng = random.Random(1)
    shown = []
    for _ in range(3):
        letter, related = L.pick_next(letters, "negotiation", seen, rng)
        seen.add(letter["id"])
        shown.append((letter["category"], related))
    # two negotiation letters first, then a related supplier-type letter
    assert [c for c, _ in shown[:2]] == ["negotiation", "negotiation"]
    assert shown[2][1] is True and shown[2][0] in L.GROUPS["suppliers"]
    assert len({*seen}) == 3


def test_pick_next_cycles_when_everything_was_seen():
    letters = [l for l in L.bundled_letters() if l["category"] in L.GROUPS["meetings"]]
    seen = {l["id"] for l in letters}
    letter, _ = L.pick_next(letters, "meeting_minutes", seen, random.Random(0))
    assert letter["category"] == "meeting_minutes"


def test_pick_next_any_category():
    letters = L.bundled_letters()
    seen: set[str] = set()
    ids = set()
    for _ in range(len(letters)):
        letter, _ = L.pick_next(letters, "any", seen, random.Random(len(seen)))
        seen.add(letter["id"])
        ids.add(letter["id"])
    assert len(ids) == len(letters)


def test_split_with_phrases_highlights_longest_and_keeps_text():
    text = "Thank you for your continued support. In return, we would ask for a discount."
    segs = L.split_with_phrases(text, ["In return", "In return, we would ask for", "continued support"])
    assert "".join(s for s, _ in segs) == text
    marked = [(s, i) for s, i in segs if i is not None]
    assert ("In return, we would ask for", 1) in marked and ("continued support", 2) in marked


@pytest.fixture
def cache_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(L, "data_dir", lambda: tmp_path)
    return tmp_path


def test_load_letters_merges_online_letters_and_caches(cache_dir, monkeypatch):
    extra = dict(L.bundled_letters()[0], id="online-99", title="Fresh from GitHub")
    payload = {"schema": 1, "letters": [extra]}

    class Resp:
        def raise_for_status(self):
            pass

        def json(self):
            return payload

    import httpx

    monkeypatch.setattr(httpx, "get", lambda *a, **k: Resp())
    letters, source = L.load_letters(force=True)
    assert source == "online" and any(l["id"] == "online-99" for l in letters)
    assert len(letters) == len(L.bundled_letters()) + 1
    cached = json.loads((cache_dir / "letters_cache.json").read_text())
    assert cached["data"]["letters"][0]["id"] == "online-99"


def test_load_letters_falls_back_when_offline(cache_dir, monkeypatch):
    import httpx

    def boom(*a, **k):
        raise httpx.ConnectError("offline")

    monkeypatch.setattr(httpx, "get", boom)
    letters, source = L.load_letters(force=True)
    assert source == "bundled" and len(letters) == len(L.bundled_letters())


def test_unknown_schema_is_ignored():
    assert L._valid({"schema": 99, "letters": [{"id": "x"}]}) == []
