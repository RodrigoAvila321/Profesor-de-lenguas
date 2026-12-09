"""Build the Mandarin Chinese data files shipped with the app.

Sources (all free and open):
  * HSK 3.0 level 1 word list ............ github.com/ivankra/hsk30 (MIT)
  * Stroke outlines and medians .......... npm package hanzi-writer-data, derived from
                                           Make Me a Hanzi graphics.txt (Arphic Public License)
  * Character decomposition / etymology .. Make Me a Hanzi dictionary.txt (LGPL-3.0+)
  * Spanish meanings and course texts .... written for this app (scripts/zh/*.tsv, course.py)

Usage:
    python scripts/zh/build_zh_data.py            # downloads the sources to a temp folder
    python scripts/zh/build_zh_data.py --src DIR  # reuse a folder with the downloaded sources

Writes src/profesor/content/zh/{hsk1.json, strokes.json, course.json} and the license files.
"""

from __future__ import annotations

import argparse
import csv
import io
import json
import re
import shutil
import sys
import tarfile
import tempfile
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
OUT = ROOT / "src" / "profesor" / "content" / "zh"
sys.path.insert(0, str(HERE))

import course  # noqa: E402  (hand-written content next to this script)

HSK_URL = "https://raw.githubusercontent.com/ivankra/hsk30/master/hsk30.csv"
HSK_LICENSE_URL = "https://raw.githubusercontent.com/ivankra/hsk30/master/LICENSE"
DICT_URL = "https://raw.githubusercontent.com/skishore/makemeahanzi/master/dictionary.txt"
STROKES_TGZ = "https://registry.npmjs.org/hanzi-writer-data/-/hanzi-writer-data-2.0.1.tgz"

LESSON_CHARS = 6
LESSON_WORDS = 10
IDS_BINARY = set("⿰⿱⿴⿵⿶⿷⿸⿹⿺⿻")
IDS_TERNARY = set("⿲⿳")
PUNCT = set("，。！？、；：")


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "profesor-de-lenguas-build"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def download(src: Path) -> None:
    src.mkdir(parents=True, exist_ok=True)
    for name, url in (("hsk30.csv", HSK_URL), ("hsk30-LICENSE", HSK_LICENSE_URL), ("dictionary.txt", DICT_URL)):
        if not (src / name).exists():
            print("downloading", url)
            (src / name).write_bytes(fetch(url))
    if not (src / "hwd" / "package").exists():
        print("downloading", STROKES_TGZ)
        data = fetch(STROKES_TGZ)
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
            members = [m for m in tar.getmembers() if m.isfile() and ".." not in m.name and not m.name.startswith("/")]
            tar.extractall(src / "hwd", members=members, filter="data")


def read_tsv(path: Path) -> dict[str, str]:
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        key, value = line.split("\t", 1)
        out[key.strip()] = value.strip()
    return out


def is_han(ch: str) -> bool:
    return "一" <= ch <= "鿿"


def parse_ids(s: str, i: int = 0):
    """Parse an Ideographic Description Sequence into a nested (op, children) tree."""
    ch = s[i]
    if ch in IDS_BINARY or ch in IDS_TERNARY:
        n = 3 if ch in IDS_TERNARY else 2
        kids, j = [], i + 1
        for _ in range(n):
            kid, j = parse_ids(s, j)
            kids.append(kid)
        return (ch, kids), j
    return ch, i + 1


def top_parts(ids: str) -> list[str]:
    if not ids or ids == "？":
        return []
    try:
        tree, _ = parse_ids(ids)
    except IndexError:
        return []
    if isinstance(tree, str):
        return []
    parts = []
    for kid in tree[1]:
        if isinstance(kid, str):
            if kid != "？":
                parts.append(kid)
        else:
            parts.extend(top_parts_from_tree(kid))
    return parts


def top_parts_from_tree(tree) -> list[str]:
    if isinstance(tree, str):
        return [] if tree == "？" else [tree]
    out = []
    for kid in tree[1]:
        out.extend(top_parts_from_tree(kid))
    return out


def clean_hsk_entry(simp: str, pinyin: str) -> tuple[str, str, str]:
    """Normalise odd entries such as '第（第二）', '有（一）些', '爸爸|爸', '谁 shéi/shuí'.

    Returns (word, pinyin, alternative form)."""
    alt = ""
    if simp == "有（一）些":
        return "有些", "yǒuxiē", "有一些"
    if "（" in simp:
        simp = simp.split("（")[0]
        pinyin = pinyin.split("(")[0].strip()
    if "|" in simp:
        forms = simp.split("|")
        pys = pinyin.split("|")
        simp, alt = forms[0], forms[1]
        pinyin = pys[0]
    if "/" in pinyin:
        pinyin = pinyin.split("/")[0]
    return simp.strip(), pinyin.strip(), alt if alt != "〇" else ""


def build(src: Path) -> None:
    chars_es = read_tsv(HERE / "chars_es.tsv")
    words_es = read_tsv(HERE / "words_es.tsv")
    dic = {}
    for line in (src / "dictionary.txt").read_text(encoding="utf-8").splitlines():
        d = json.loads(line)
        dic[d["character"]] = d
    stroke_dir = src / "hwd" / "package"

    def strokes_of(ch: str):
        p = stroke_dir / f"{ch}.json"
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None

    rows = [r for r in csv.DictReader(io.StringIO((src / "hsk30.csv").read_text(encoding="utf-8"))) if r["Level"] == "1"]
    cleaned = [(idx, r, *clean_hsk_entry(r["Simplified"], r["Pinyin"])) for idx, r in enumerate(rows)]
    counts: dict[str, int] = {}
    for _, _, w, _, _ in cleaned:
        counts[w] = counts.get(w, 0) + 1
    words = []
    seen_keys = set()
    for idx, r, w, py, alt in cleaned:
        # The same word with two readings (地, 干, 还) is keyed by its reading.
        key = f"{w}|{py}" if counts[w] > 1 else w
        if key in seen_keys:
            raise SystemExit(f"duplicate word key {key}")
        seen_keys.add(key)
        words.append({"id": key, "w": w, "py": py, "alt": alt, "pos": r["POS"], "order": idx})

    for x in words:
        es = words_es.get(x["id"]) or words_es.get(x["w"])
        if not es:
            raise SystemExit(f"missing Spanish meaning for word {x['id']}")
        x["es"] = es
    unused = set(words_es) - {x["id"] for x in words} - {x["w"] for x in words}
    if unused:
        raise SystemExit(f"Spanish meanings for unknown words: {sorted(unused)}")

    # --- characters -------------------------------------------------------
    char_list: list[str] = []
    for x in words:
        for ch in x["w"]:
            if is_han(ch) and ch not in char_list:
                char_list.append(ch)
    missing = [c for c in char_list if c not in chars_es]
    if missing:
        raise SystemExit(f"missing Spanish meaning for characters: {''.join(missing)}")
    extra = set(chars_es) - set(char_list)
    if extra:
        raise SystemExit(f"Spanish meanings for non-HSK characters: {''.join(sorted(extra))}")

    single_py: dict[str, list[str]] = {}
    for x in words:
        if len(x["w"]) == 1:
            single_py.setdefault(x["w"], []).append(x["py"])
    py_override = {"子": "zǐ", "地": "dì", "干": "gān", "还": "hái", "得": "dé", "教": "jiāo", "觉": "jué", "谁": "shéi"}
    alt_readings = {
        "地": ["de"], "干": ["gàn"], "还": ["huán"], "得": ["de", "děi"], "教": ["jiào"], "觉": ["jiào"],
        "了": ["liǎo"], "着": ["zháo"], "重": ["chóng"], "行": ["háng"], "好": ["hào"], "少": ["shào"],
        "子": ["zi"], "都": ["dū"], "长": [], "和": ["huo"], "会": ["kuài"], "场": ["cháng"], "相": [],
    }

    word_count = {c: sum(c in x["w"] for x in words) for c in char_list}
    stroke_count = {}
    for c in char_list:
        data = strokes_of(c)
        if not data:
            raise SystemExit(f"no stroke data for {c}")
        stroke_count[c] = len(data["strokes"])

    first = [c for c in course.FIRST_CHARS]
    bad_first = [c for c in first if c not in char_list]
    if bad_first or len(set(first)) != len(first):
        raise SystemExit(f"FIRST_CHARS problem: {bad_first}")
    rest = sorted((c for c in char_list if c not in first), key=lambda c: (stroke_count[c], -word_count[c], char_list.index(c)))
    ordered = first + rest

    rad_meanings = {r["r"]: r["es"] for r in course.RADICALS}
    chars_out = []
    for i, c in enumerate(ordered):
        d = dic.get(c, {})
        py = py_override.get(c) or (single_py.get(c) or [None])[0] or (d.get("pinyin") or [""])[0]
        ety = d.get("etymology") or {}
        ids = d.get("decomposition", "")
        parts = top_parts(ids) if "？" not in ids else []  # skip partial (unknown) decompositions
        chars_out.append(
            {
                "c": c,
                "py": py,
                "alt": [a for a in alt_readings.get(c, []) if a != py],
                "es": chars_es[c],
                "strokes": stroke_count[c],
                "radical": d.get("radical", ""),
                "parts": parts,
                "etym": {k: ety[k] for k in ("type", "semantic", "phonetic") if k in ety},
                "lesson": i // LESSON_CHARS + 1,
            }
        )
    char_index = {c["c"]: i for i, c in enumerate(chars_out)}

    # Meanings for components that are not HSK 1 characters (shown in the character card).
    comp_info = {}
    for c in chars_out:
        for p in c["parts"]:
            if p in char_index or p in comp_info:
                continue
            pd = dic.get(p, {})
            comp_info[p] = {"py": (pd.get("pinyin") or [""])[0], "es": rad_meanings.get(p, "")}

    # --- words ordered by the characters they need --------------------------
    for x in words:
        idxs = [char_index[ch] for ch in x["w"] if is_han(ch)]
        x["need"] = max(idxs)
        x["chars"] = [ch for ch in x["w"] if is_han(ch)]
    words.sort(key=lambda x: (x["need"], x["order"]))
    for i, x in enumerate(words):
        x["lesson"] = i // LESSON_WORDS + 1
        x["need_lesson"] = chars_out[x["need"]]["lesson"]
        del x["order"], x["need"]

    # --- radicals: examples among HSK 1 characters ---------------------------
    radicals = []
    for r in course.RADICALS:
        # Make Me a Hanzi writes some variant shapes with their full form (⻊ -> 足).
        targets = {r["r"], *r.get("match", [])}
        examples = [
            c["c"]
            for c in chars_out
            if c["c"] not in targets
            and (c["radical"] in targets or (c["etym"].get("type") != "pictographic" and targets & set(c["parts"])))
        ]
        radicals.append({k: v for k, v in r.items() if k != "match"} | {"examples": examples[:8]})

    # --- sentences -----------------------------------------------------------
    by_word = {}
    for x in words:
        by_word.setdefault(x["w"], x)
    sentences = []
    for text, es in course.SENTENCES:
        tokens = []
        for tok in text.split():
            if tok in PUNCT:
                tokens.append({"t": tok, "py": ""})
                continue
            w, _, forced = tok.partition("|")
            if w not in by_word:
                raise SystemExit(f"sentence token not in HSK 1: {w} ({text})")
            tokens.append({"t": w, "py": forced or by_word[w]["py"]})
        need = max(char_index[ch] for t in tokens for ch in t["t"] if is_han(ch))
        sentences.append({"zh": "".join(t["t"] for t in tokens), "tokens": tokens, "es": es, "need_lesson": chars_out[need]["lesson"]})
    sentences.sort(key=lambda s: s["need_lesson"])

    # --- checks for the stroke lessons ---------------------------------------
    for s in course.STROKES:
        data = strokes_of(s["char"])
        if not data or s["index"] >= len(data["strokes"]):
            raise SystemExit(f"bad stroke example {s}")
    drills = []
    for d in course.TONE_DRILLS:
        drills.append({"syllable": d["syllable"], "chars": d["chars"], "pinyin": course.TONE_DRILL_PINYIN[d["syllable"]]})

    # --- stroke data shipped with the app -----------------------------------
    needed = set(char_index)
    needed |= {s["char"] for s in course.STROKES} | {r["char"] for r in course.STROKE_RULES}
    for r in course.RADICALS:
        needed.add(r["r"])
        if len(r["full"]) == 1:
            needed.add(r["full"])
    strokes_out = {}
    for ch in sorted(needed):
        data = strokes_of(ch)
        if not data:
            print("note: no stroke data for", ch)
            continue
        item = {"s": data["strokes"], "m": data["medians"]}
        if data.get("radStrokes"):
            item["r"] = data["radStrokes"]
        strokes_out[ch] = item

    OUT.mkdir(parents=True, exist_ok=True)
    hsk = {
        "schema": 1,
        "source": "HSK 3.0 (2021) nivel 1",
        "lesson_size": {"chars": LESSON_CHARS, "words": LESSON_WORDS},
        "chars": chars_out,
        "components": comp_info,
        "words": words,
    }
    course_out = {
        "schema": 1,
        "tones": course.TONES,
        "initials": course.INITIALS,
        "finals": course.FINALS,
        "tone_rules": course.TONE_RULES,
        "tone_drills": drills,
        "strokes": course.STROKES,
        "stroke_rules": course.STROKE_RULES,
        "radicals": radicals,
        "sentences": sentences,
    }
    (OUT / "hsk1.json").write_text(json.dumps(hsk, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (OUT / "course.json").write_text(json.dumps(course_out, ensure_ascii=False, indent=1), encoding="utf-8")
    (OUT / "strokes.json").write_text(json.dumps(strokes_out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    shutil.copy(stroke_dir / "ARPHICPL.TXT", OUT / "ARPHICPL.TXT")
    (OUT / "LICENSE-hsk30.txt").write_text((src / "hsk30-LICENSE").read_text(encoding="utf-8"), encoding="utf-8")
    print(f"chars={len(chars_out)} words={len(words)} sentences={len(sentences)} strokes={len(strokes_out)}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, help="folder with the downloaded sources (created if missing)")
    args = ap.parse_args()
    if args.src:
        download(args.src)
        build(args.src)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            download(Path(tmp))
            build(Path(tmp))


if __name__ == "__main__":
    main()
