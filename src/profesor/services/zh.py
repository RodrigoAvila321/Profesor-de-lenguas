"""Mandarin Chinese course data and the handwriting engine.

* Course data (HSK 3.0 level 1, radicals, pinyin lessons, sentences) ships with the app in
  content/zh/ and works offline. Spanish explanations were written for this app.
* Stroke outlines and medians come from Make Me a Hanzi / hanzi-writer-data (Arphic Public
  License). They use a 1024-unit box with the y axis pointing up (baseline offset 900).
* `stroke_matches` is a Python port of the stroke-matching approach used by Hanzi Writer
  (MIT, github.com/chanind/hanzi-writer): distance to the stroke median, start/end points,
  direction, length and a rotation-tolerant Fréchet shape fit.
"""

from __future__ import annotations

import json
import math
import random
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

CONTENT = Path(__file__).resolve().parent.parent / "content" / "zh"

VOICES = {
    "zh-CN-XiaoxiaoNeural": "Xiaoxiao (voz femenina)",
    "zh-CN-YunxiNeural": "Yunxi (voz masculina)",
}
DEFAULT_VOICE = "zh-CN-XiaoxiaoNeural"


# ---------------------------------------------------------------------------
# Course data
# ---------------------------------------------------------------------------


@lru_cache(maxsize=1)
def hsk() -> dict:
    return json.loads((CONTENT / "hsk1.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def course() -> dict:
    return json.loads((CONTENT / "course.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _strokes() -> dict:
    return json.loads((CONTENT / "strokes.json").read_text(encoding="utf-8"))


def stroke_data(ch: str) -> dict | None:
    """{"s": [svg path per stroke], "m": [[[x, y], ...] median per stroke], "r": [radical stroke indexes]}"""
    return _strokes().get(ch)


def chars() -> list[dict]:
    return hsk()["chars"]


def words() -> list[dict]:
    return hsk()["words"]


@lru_cache(maxsize=1)
def _char_index() -> dict[str, dict]:
    return {c["c"]: c for c in chars()}


@lru_cache(maxsize=1)
def _word_index() -> dict[str, dict]:
    return {w["id"]: w for w in words()}


def char_info(ch: str) -> dict | None:
    return _char_index().get(ch)


def word_info(word_id: str) -> dict | None:
    return _word_index().get(word_id)


def char_lessons() -> list[list[dict]]:
    out: dict[int, list[dict]] = {}
    for c in chars():
        out.setdefault(c["lesson"], []).append(c)
    return [out[k] for k in sorted(out)]


def word_lessons() -> list[list[dict]]:
    out: dict[int, list[dict]] = {}
    for w in words():
        out.setdefault(w["lesson"], []).append(w)
    return [out[k] for k in sorted(out)]


def words_with_char(ch: str, limit: int = 6) -> list[dict]:
    found = [w for w in words() if ch in w["w"]]
    found.sort(key=lambda w: (len(w["w"]), w["lesson"]))
    return found[:limit]


def component_info(part: str) -> tuple[str, str]:
    """(pinyin, Spanish meaning) of a component, if known."""
    c = char_info(part)
    if c:
        return c["py"], c["es"]
    for r in course()["radicals"]:
        if r["r"] == part:
            return r["pinyin"], r["es"]
    info = hsk()["components"].get(part, {})
    return info.get("py", ""), info.get("es", "")


def radical_info(part: str) -> dict | None:
    for r in course()["radicals"]:
        if part in (r["r"], r["full"]):
            return r
    return None


ETYMOLOGY_ES = {
    "pictographic": "Pictograma: es un dibujo simplificado de lo que significa.",
    "ideographic": "Ideograma: combina componentes cuyas ideas juntas forman el significado.",
    "pictophonetic": "Semántico-fonético: un componente da la pista del significado y otro la de la pronunciación.",
}


def etymology_text(c: dict) -> str:
    ety = c.get("etym") or {}
    kind = ety.get("type", "")
    text = ETYMOLOGY_ES.get(kind, "")
    if kind == "ideographic" and not c.get("parts"):
        text = "Ideograma: representa una idea abstracta con trazos simples, no el dibujo de un objeto."
    if kind == "pictophonetic":
        sem, pho = ety.get("semantic"), ety.get("phonetic")
        bits = []
        if sem:
            meaning = component_info(sem)[1]
            bits.append(f"{sem}{f' ({meaning})' if meaning else ''} aporta el significado")
        if pho:
            pinyin = component_info(pho)[0]
            bits.append(f"{pho}{f' ({pinyin})' if pinyin else ''} aporta el sonido")
        if bits:
            text = "Semántico-fonético: " + " y ".join(bits) + "."
    return text


# ---------------------------------------------------------------------------
# Pinyin helpers
# ---------------------------------------------------------------------------

_MARKS = {"a": "āáǎà", "e": "ēéěè", "i": "īíǐì", "o": "ōóǒò", "u": "ūúǔù", "ü": "ǖǘǚǜ"}
_MARKED = {m: (base, i + 1) for base, marks in _MARKS.items() for i, m in enumerate(marks)}
TONE_NAMES = {1: "primer tono", 2: "segundo tono", 3: "tercer tono", 4: "cuarto tono", 0: "tono neutro"}
TONE_SYMBOLS = {1: "ˉ", 2: "ˊ", 3: "ˇ", 4: "ˋ", 0: "·"}


def tones_of(pinyin: str) -> list[int]:
    """Tones of the marked vowels, left to right (neutral syllables have no mark)."""
    return [_MARKED[ch][1] for ch in pinyin if ch in _MARKED]


def syllable_tone(syllable: str) -> int:
    t = tones_of(syllable)
    return t[0] if t else 0


def retone(pinyin: str, new_tones: list[int]) -> str:
    """Replace the tone of each marked vowel (in order) by `new_tones`."""
    out, k = [], 0
    for ch in pinyin:
        if ch in _MARKED and k < len(new_tones):
            base, _ = _MARKED[ch]
            out.append(_MARKS[base][new_tones[k] - 1])
            k += 1
        else:
            out.append(ch)
    return "".join(out)


def pinyin_variants(pinyin: str, n: int = 3, rng: random.Random | None = None) -> list[str]:
    """Up to `n` distinct versions of `pinyin` with different tones (distractors)."""
    rng = rng or random.Random()
    tones = tones_of(pinyin)
    if not tones:
        return []
    seen = {pinyin}
    out: list[str] = []
    attempts = 0
    while len(out) < n and attempts < 60:
        attempts += 1
        new = list(tones)
        for _ in range(rng.randint(1, len(tones))):
            i = rng.randrange(len(tones))
            new[i] = rng.choice([t for t in (1, 2, 3, 4) if t != tones[i]])
        cand = retone(pinyin, new)
        if cand not in seen:
            seen.add(cand)
            out.append(cand)
    return out


def strip_tones(pinyin: str) -> str:
    return "".join(_MARKED[ch][0] if ch in _MARKED else ch for ch in pinyin)


# ---------------------------------------------------------------------------
# Geometry: SVG paths and coordinates
# ---------------------------------------------------------------------------

BOX = 1024.0
BASELINE = 900.0  # data y-axis points up; screen_y = (900 - y)


def parse_path(d: str) -> list[tuple]:
    """Parse the absolute M/L/Q/C/Z paths used by Make Me a Hanzi."""
    tokens = re.findall(r"[MLQCZ]|-?\d+(?:\.\d+)?", d)
    out: list[tuple] = []
    i = 0
    sizes = {"M": 2, "L": 2, "Q": 4, "C": 6, "Z": 0}
    cmd = None
    while i < len(tokens):
        tok = tokens[i]
        if tok in sizes:
            cmd = tok
            i += 1
            if cmd == "Z":
                out.append(("Z",))
                continue
        if cmd is None:
            raise ValueError(f"bad path: {d[:40]}")
        n = sizes[cmd]
        nums = [float(x) for x in tokens[i : i + n]]
        if len(nums) < n:
            break
        out.append((cmd, *nums))
        i += n
        if cmd == "M":
            cmd = "L"  # implicit lineto after moveto
    return out


def to_screen(x: float, y: float, size: float) -> tuple[float, float]:
    k = size / BOX
    return x * k, (BASELINE - y) * k


def to_data(px: float, py: float, size: float) -> tuple[float, float]:
    k = size / BOX
    return px / k, BASELINE - py / k


# ---------------------------------------------------------------------------
# Stroke matching (port of Hanzi Writer's strokeMatches)
# ---------------------------------------------------------------------------

Point = tuple[float, float]

AVG_DIST_THRESHOLD = 350.0
COSINE_SIMILARITY_THRESHOLD = 0.0
START_AND_END_DIST_THRESHOLD = 250.0
FRECHET_THRESHOLD = 0.4
MIN_LEN_THRESHOLD = 0.35
SHAPE_FIT_ROTATIONS = [math.pi / 16, math.pi / 32, 0.0, -math.pi / 32, -math.pi / 16]


@dataclass
class StrokeResult:
    is_match: bool
    backwards: bool = False
    avg_dist: float = 0.0


def _dist(a: Point, b: Point) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _length(points: list[Point]) -> float:
    return sum(_dist(points[i], points[i + 1]) for i in range(len(points) - 1))


def _strip_duplicates(points: list[Point]) -> list[Point]:
    out: list[Point] = []
    for p in points:
        if not out or _dist(out[-1], p) > 1e-9:
            out.append(p)
    return out


def _vectors(points: list[Point]) -> list[Point]:
    return [(points[i + 1][0] - points[i][0], points[i + 1][1] - points[i][1]) for i in range(len(points) - 1)]


def _cosine(a: Point, b: Point) -> float:
    na, nb = math.hypot(*a), math.hypot(*b)
    if na == 0 or nb == 0:
        return 0.0
    return (a[0] * b[0] + a[1] * b[1]) / (na * nb)


def resample(curve: list[Point], n: int = 30) -> list[Point]:
    """`n` points evenly spaced along the polyline."""
    if len(curve) < 2:
        return list(curve) * n if curve else []
    total = _length(curve)
    if total == 0:
        return [curve[0]] * n
    step = total / (n - 1)
    out = [curve[0]]
    seg, pos_in_seg = 0, 0.0
    dist_needed = step
    a, b = curve[0], curve[1]
    seg_len = _dist(a, b)
    while len(out) < n - 1:
        remaining = seg_len - pos_in_seg
        if remaining >= dist_needed:
            pos_in_seg += dist_needed
            t = pos_in_seg / seg_len if seg_len else 0
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
            dist_needed = step
        else:
            dist_needed -= remaining
            seg += 1
            if seg >= len(curve) - 1:
                break
            a, b = curve[seg], curve[seg + 1]
            seg_len = _dist(a, b)
            pos_in_seg = 0.0
    while len(out) < n:
        out.append(curve[-1])
    out[-1] = curve[-1]
    return out


def _subdivide(curve: list[Point], max_len: float = 0.05) -> list[Point]:
    out = [curve[0]]
    for p in curve[1:]:
        prev = out[-1]
        d = _dist(prev, p)
        if d > max_len:
            k = math.ceil(d / max_len)
            for j in range(1, k):
                t = j / k
                out.append((prev[0] + (p[0] - prev[0]) * t, prev[1] + (p[1] - prev[1]) * t))
        out.append(p)
    return out


def normalize_curve(curve: list[Point]) -> list[Point]:
    pts = resample(curve, 30)
    mx = sum(p[0] for p in pts) / len(pts)
    my = sum(p[1] for p in pts) / len(pts)
    pts = [(p[0] - mx, p[1] - my) for p in pts]
    scale = math.sqrt((pts[0][0] ** 2 + pts[0][1] ** 2 + pts[-1][0] ** 2 + pts[-1][1] ** 2) / 2) or 1.0
    pts = [(p[0] / scale, p[1] / scale) for p in pts]
    return _subdivide(pts)


def _rotate(curve: list[Point], theta: float) -> list[Point]:
    c, s = math.cos(theta), math.sin(theta)
    return [(c * x - s * y, s * x + c * y) for x, y in curve]


def frechet(a: list[Point], b: list[Point]) -> float:
    """Discrete Fréchet distance (iterative DP)."""
    n, m = len(a), len(b)
    prev = [0.0] * m
    for i in range(n):
        cur = [0.0] * m
        for j in range(m):
            d = _dist(a[i], b[j])
            if i == 0 and j == 0:
                cur[j] = d
            elif i == 0:
                cur[j] = max(cur[j - 1], d)
            elif j == 0:
                cur[j] = max(prev[0], d)
            else:
                cur[j] = max(min(prev[j], prev[j - 1], cur[j - 1]), d)
        prev = cur
    return prev[-1]


def _shape_fit(c1: list[Point], c2: list[Point], leniency: float) -> bool:
    n1, n2 = normalize_curve(c1), normalize_curve(c2)
    best = min(frechet(n1, _rotate(n2, th)) for th in SHAPE_FIT_ROTATIONS)
    return best <= FRECHET_THRESHOLD * leniency


def _avg_distance(points: list[Point], median: list[Point]) -> float:
    return sum(min(_dist(p, m) for m in median) for p in points) / len(points)


def _match_data(points: list[Point], median: list[Point], stroke_num: int, leniency: float, outline_visible: bool, check_backwards: bool = True) -> StrokeResult:
    avg = _avg_distance(points, median)
    dist_mod = 0.5 if (outline_visible or stroke_num > 0) else 1.0
    if avg > AVG_DIST_THRESHOLD * dist_mod * leniency:
        return StrokeResult(False, False, avg)
    start_end = (
        _dist(median[0], points[0]) <= START_AND_END_DIST_THRESHOLD * leniency
        and _dist(median[-1], points[-1]) <= START_AND_END_DIST_THRESHOLD * leniency
    )
    edge_vectors = _vectors(points)
    stroke_vectors = _vectors(median)
    if edge_vectors and stroke_vectors:
        sims = [max(_cosine(sv, ev) for sv in stroke_vectors) for ev in edge_vectors]
        direction = sum(sims) / len(sims) > COSINE_SIMILARITY_THRESHOLD
    else:
        direction = False
    length_ok = leniency * (_length(points) + 25) / (_length(median) + 25) >= MIN_LEN_THRESHOLD
    shape_ok = _shape_fit(points, median, leniency)
    ok = start_end and direction and length_ok and shape_ok
    if check_backwards and not ok:
        back = _match_data(list(reversed(points)), median, stroke_num, leniency, outline_visible, check_backwards=False)
        if back.is_match:
            return StrokeResult(False, True, avg)
    return StrokeResult(ok, False, avg)


def stroke_matches(
    points: list[Point],
    medians: list[list[list[float]]],
    stroke_num: int,
    leniency: float = 1.0,
    outline_visible: bool = False,
) -> StrokeResult:
    """Does the user's stroke (data coordinates) match stroke `stroke_num` of the character?"""
    pts = _strip_duplicates([(float(x), float(y)) for x, y in points])
    if len(pts) < 2:
        return StrokeResult(False)
    median = [(float(x), float(y)) for x, y in medians[stroke_num]]
    res = _match_data(pts, median, stroke_num, leniency, outline_visible)
    if not res.is_match:
        return res
    # If a later stroke fits clearly better, the learner probably drew that one instead.
    closest = res.avg_dist
    for k in range(stroke_num + 1, len(medians)):
        later = [(float(x), float(y)) for x, y in medians[k]]
        other = _match_data(pts, later, k, leniency, outline_visible, check_backwards=False)
        if other.is_match and other.avg_dist < closest:
            closest = other.avg_dist
    if closest < res.avg_dist:
        adjust = (0.6 * (closest + res.avg_dist)) / (2 * res.avg_dist)
        res = _match_data(pts, median, stroke_num, leniency * adjust, outline_visible)
    return res


def partial_polyline(points: list[Point], t: float) -> list[Point]:
    """First fraction `t` (0..1) of a polyline, for the stroke-order animation."""
    if t >= 1 or len(points) < 2:
        return list(points)
    target = _length(points) * max(0.0, t)
    out = [points[0]]
    walked = 0.0
    for i in range(len(points) - 1):
        a, b = points[i], points[i + 1]
        d = _dist(a, b)
        if walked + d >= target:
            f = (target - walked) / d if d else 0
            out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
            return out
        walked += d
        out.append(b)
    return out


def median_length(median: list[list[float]]) -> float:
    return _length([(float(x), float(y)) for x, y in median])
