"""Free study tools for Reading (no Anthropic tokens).

- Translation: MyMemory public API (free; ~5,000 chars/day anonymous, ~50,000 with an email).
- Definitions: Free Dictionary API (dictionaryapi.dev, free, no key).
- Glossary: words in the article that are uncommon for the learner's level,
  using a bundled English word-frequency list.
- Exercise: gap-fill questions built from the article's own sentences.

Results are cached on disk so re-reading an article does not spend the free quota again.
"""

from __future__ import annotations

import hashlib
import html
import json
import random
import re
import threading
from functools import lru_cache
from pathlib import Path

from ..config import data_dir

MYMEMORY_URL = "https://api.mymemory.translated.net/get"
DICTIONARY_URL = "https://api.dictionaryapi.dev/api/v2/entries/en/{word}"
MAX_QUERY_BYTES = 450  # MyMemory accepts up to 500 bytes per request
USER_AGENT = "ProfesorDeLenguas/1.0 (personal English study app)"


class FreeToolsError(Exception):
    """A user-presentable error."""


# ---------------------------------------------------------------------------
# Disk cache
# ---------------------------------------------------------------------------


class _JsonCache:
    def __init__(self, name: str):
        self.name = name
        self._lock = threading.Lock()
        self._data: dict | None = None

    @property
    def path(self) -> Path:
        return data_dir() / f"{self.name}.json"

    def _load(self) -> dict:
        if self._data is None:
            try:
                self._data = json.loads(self.path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                self._data = {}
        return self._data

    @staticmethod
    def key(text: str) -> str:
        return hashlib.sha1(text.encode("utf-8")).hexdigest()

    def get(self, text: str):
        with self._lock:
            return self._load().get(self.key(text))

    def put(self, text: str, value) -> None:
        with self._lock:
            data = self._load()
            data[self.key(text)] = value
            try:
                tmp = self.path.with_suffix(".tmp")
                tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
                tmp.replace(self.path)
            except OSError:
                pass


_translations = _JsonCache("translations_cache")
_definitions = _JsonCache("definitions_cache")


def _http_get_json(url: str, params: dict | None = None, timeout: float = 15.0):
    import httpx

    try:
        r = httpx.get(url, params=params, timeout=timeout, follow_redirects=True, headers={"User-Agent": USER_AGENT})
    except httpx.HTTPError as e:
        raise FreeToolsError("No connection to the free online service. Check your internet.") from e
    if r.status_code == 404:
        return None
    try:
        return r.json()
    except ValueError as e:
        raise FreeToolsError(f"The free service returned an unexpected answer ({r.status_code}).") from e


# ---------------------------------------------------------------------------
# Translation (MyMemory)
# ---------------------------------------------------------------------------


def split_for_translation(text: str, max_bytes: int = MAX_QUERY_BYTES) -> list[str]:
    """Split text into chunks under `max_bytes` (UTF-8), preferring sentence, then comma, then word boundaries."""
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []

    def size(s: str) -> int:
        return len(s.encode("utf-8"))

    def split_piece(piece: str, seps: list[str]) -> list[str]:
        if size(piece) <= max_bytes:
            return [piece]
        if not seps:
            # Hard split on words
            out, cur = [], ""
            for w in piece.split(" "):
                cand = f"{cur} {w}".strip()
                if size(cand) > max_bytes and cur:
                    out.append(cur)
                    cur = w
                else:
                    cur = cand
            return out + ([cur] if cur else [])
        sep, rest = seps[0], seps[1:]
        parts = re.split(sep, piece)
        out = []
        for p in parts:
            out.extend(split_piece(p.strip(), rest))
        return [p for p in out if p]

    pieces = split_piece(text, [r"(?<=[.!?])\s+", r"(?<=[,;:])\s+"])
    # Re-pack small pieces together to save requests.
    chunks, cur = [], ""
    for p in pieces:
        cand = f"{cur} {p}".strip()
        if size(cand) <= max_bytes:
            cur = cand
        else:
            if cur:
                chunks.append(cur)
            cur = p
    if cur:
        chunks.append(cur)
    return chunks


def _translate_chunk(chunk: str, email: str = "") -> str:
    cached = _translations.get(chunk)
    if cached is not None:
        return cached
    params = {"q": chunk, "langpair": "en|es"}
    if email.strip():
        params["de"] = email.strip()
    data = _http_get_json(MYMEMORY_URL, params)
    if not isinstance(data, dict):
        raise FreeToolsError("The free translation service did not answer. Try again later.")
    status = str(data.get("responseStatus", ""))
    translated = html.unescape((data.get("responseData") or {}).get("translatedText") or "")
    if "MYMEMORY WARNING" in translated.upper() or data.get("quotaFinished") or status == "429":
        raise FreeToolsError(
            "The daily limit of free translations has been reached. It resets within 24 hours. "
            "Add an email in Settings to raise the limit to about 50,000 characters a day."
        )
    if status != "200" or not translated:
        detail = data.get("responseDetails") or status
        raise FreeToolsError(f"The free translation service returned an error: {detail}")
    _translations.put(chunk, translated)
    return translated


def translate_text(text: str, email: str = "") -> str:
    return " ".join(_translate_chunk(c, email) for c in split_for_translation(text))


def translate_paragraphs(paragraphs: list[str], email: str = "") -> list[str]:
    """Blocking. Translate each paragraph (EN -> ES) with MyMemory, using the local cache."""
    return [translate_text(p, email) if p.strip() else "" for p in paragraphs]


# ---------------------------------------------------------------------------
# Dictionary (dictionaryapi.dev)
# ---------------------------------------------------------------------------


def _candidate_forms(word: str) -> list[str]:
    w = word.lower().strip("'’")
    forms = [w]
    if w.endswith("ies") and len(w) > 4:
        forms.append(w[:-3] + "y")
    if w.endswith("es") and len(w) > 4:
        forms.append(w[:-2])
    if w.endswith("s") and len(w) > 3:
        forms.append(w[:-1])
    if w.endswith("ed") and len(w) > 4:
        forms += [w[:-2], w[:-1]]
        if len(w) > 5 and w[-3] == w[-4]:
            forms.append(w[:-3])
    if w.endswith("ing") and len(w) > 5:
        forms += [w[:-3], w[:-3] + "e"]
        if w[-4] == w[-5]:
            forms.append(w[:-4])
    seen, out = set(), []
    for f in forms:
        if f and f not in seen:
            seen.add(f)
            out.append(f)
    return out


def parse_dictionary_entry(word: str, data) -> dict | None:
    if not isinstance(data, list) or not data:
        return None
    entry = data[0]
    phonetic = entry.get("phonetic") or next((p.get("text") for p in entry.get("phonetics", []) if p.get("text")), "")
    best = None
    for meaning in entry.get("meanings", []):
        for d in meaning.get("definitions", []):
            cand = {
                "word": word,
                "headword": entry.get("word", word),
                "phonetic": phonetic or "",
                "part_of_speech": meaning.get("partOfSpeech", ""),
                "definition": d.get("definition", ""),
                "example": d.get("example", ""),
            }
            if best is None:
                best = cand
            if cand["example"]:
                return cand
    return best


def define_word(word: str) -> dict | None:
    """Blocking. English definition from the Free Dictionary API (cached). None if not found."""
    word = word.strip()
    if not word:
        return None
    cached = _definitions.get(word.lower())
    if cached is not None:
        return cached or None
    result = None
    for form in _candidate_forms(word):
        data = _http_get_json(DICTIONARY_URL.format(word=form))
        result = parse_dictionary_entry(word, data)
        if result:
            break
    _definitions.put(word.lower(), result or {})
    return result


# ---------------------------------------------------------------------------
# Automatic glossary and gap-fill exercise
# ---------------------------------------------------------------------------

_WORDS_FILE = Path(__file__).resolve().parent.parent / "content" / "word_frequency.txt"

# Words more frequent than this rank are considered "known" at each level.
LEVEL_KNOWN_RANK = {"A1": 1500, "A2": 2500, "B1": 4000, "B2": 6000, "C1": 9000, "C2": 13000}


@lru_cache(maxsize=1)
def word_ranks() -> dict[str, int]:
    ranks: dict[str, int] = {}
    for i, line in enumerate(l for l in _WORDS_FILE.read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")):
        ranks.setdefault(line.strip(), i)
    return ranks


def _rank(word: str) -> int | None:
    ranks = word_ranks()
    for form in _candidate_forms(word):
        if form in ranks:
            return ranks[form]
    return None


_SENT_SPLIT = re.compile(r"(?<=[.!?])\s+")
_WORD = re.compile(r"[A-Za-z][A-Za-z'’-]*[A-Za-z]")


def sentences(paragraphs: list[str]) -> list[str]:
    out = []
    for p in paragraphs:
        out.extend(s.strip() for s in _SENT_SPLIT.split(p) if s.strip())
    return out


def extract_glossary_words(paragraphs: list[str], level: str, limit: int = 8) -> list[str]:
    """Pick the words a learner at `level` is least likely to know, skipping names and very common words."""
    known = LEVEL_KNOWN_RANK.get(level, 4000)
    lower_seen: dict[str, int] = {}
    capital_only: dict[str, bool] = {}
    first_index: dict[str, int] = {}
    position = 0
    for sent in sentences(paragraphs):
        for i, m in enumerate(_WORD.finditer(sent)):
            w = m.group(0).replace("’", "'")
            if "'" in w:
                continue
            key = w.lower()
            position += 1
            first_index.setdefault(key, position)
            lower_seen[key] = lower_seen.get(key, 0) + 1
            is_cap = w[0].isupper()
            if i == 0:
                continue  # sentence start: capitalisation says nothing
            capital_only[key] = capital_only.get(key, True) and is_cap
    candidates = []
    for key in lower_seen:
        if len(key) < 4 or capital_only.get(key, False):
            continue
        rank = _rank(key)
        if rank is not None and rank < known:
            continue
        # Prefer words that exist in the list (real vocabulary) just above the learner's level,
        # then rarer/unknown words (often technical terms).
        score = (rank if rank is not None else 50000)
        candidates.append((score, first_index[key], key))
    candidates.sort()
    return [k for _, _, k in candidates[:limit]]


def _suffix(word: str) -> str:
    for suf in ("ies", "ing", "ed", "ity", "ion", "ment", "ness", "ly", "s"):
        if word.lower().endswith(suf):
            return suf
    return ""


def make_gap_fill(paragraphs: list[str], words: list[str], n: int = 5, rng: random.Random | None = None) -> list[dict]:
    """Multiple-choice questions: an article sentence with one key word hidden.

    Each question uses a different sentence; distractors are other key words,
    preferring the same ending (e.g. -s, -ed, -ing) so the grammar does not give the answer away.
    """
    rng = rng or random.Random(0)
    sents = sentences(paragraphs)
    used: set[str] = set()
    questions = []
    for word in words:
        if len(questions) >= n:
            break
        pattern = re.compile(rf"\b{re.escape(word)}\b", re.IGNORECASE)
        sent = next((s for s in sents if s not in used and pattern.search(s) and len(s.split()) >= 6), None)
        if not sent:
            continue
        used.add(sent)
        match = pattern.search(sent)
        shown = match.group(0)
        gapped = sent[: match.start()] + "_____" + sent[match.end():]
        others = [w for w in words if w.lower() != word.lower() and not re.search(rf"\b{re.escape(w)}\b", gapped, re.IGNORECASE)]
        rng.shuffle(others)
        others.sort(key=lambda w: _suffix(w) != _suffix(shown))
        options = [shown] + others[:3]
        if len(options) < 3:
            continue
        rng.shuffle(options)
        questions.append(
            {
                "question": f"Complete the sentence: {gapped}",
                "options": options,
                "answer_index": options.index(shown),
                "explanation": f"The missing word is \u201c{shown}\u201d.",
                "explanation_es": f"La palabra que falta es \u201c{shown}\u201d.",
            }
        )
    return questions
