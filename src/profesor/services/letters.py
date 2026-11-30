"""Professional letter examples for Writing (free, no AI).

The library is a curated JSON file kept in the project's GitHub repository
(src/profesor/content/letters.json). The app downloads the latest copy from
GitHub so new letters appear without releasing a new app version, caches it
locally, and falls back to the copy bundled with the app when offline.
"""

from __future__ import annotations

import json
import random
import re
import time
from functools import lru_cache
from pathlib import Path

from ..config import data_dir

SCHEMA = 1
LETTERS_URL = "https://raw.githubusercontent.com/RodrigoAvila321/Profesor-de-lenguas/HEAD/src/profesor/content/letters.json"
BUNDLED = Path(__file__).resolve().parent.parent / "content" / "letters.json"
REFRESH_SECONDS = 6 * 3600

CATEGORIES = {
    "introduction": ("Introductions", "Presentaciones"),
    "follow_up": ("Follow-up after a meeting", "Seguimiento después de una reunión"),
    "request": ("Requests", "Solicitudes"),
    "meeting_invitation": ("Meeting invitations and changes", "Invitaciones y cambios de reunión"),
    "meeting_minutes": ("Meeting minutes", "Actas de reunión"),
    "supplier": ("Suppliers: orders and quotations", "Proveedores: pedidos y cotizaciones"),
    "negotiation": ("Negotiation", "Negociación"),
    "complaint": ("Formal complaints", "Reclamos formales"),
    "update": ("Status updates", "Actualizaciones de estado"),
    "kpi_report": ("KPI reports", "Informes de KPI"),
    "executive_summary": ("Executive summaries", "Resúmenes ejecutivos"),
    "incident_report": ("Incident reports", "Informes de incidentes"),
    "apology": ("Apologies to clients", "Disculpas a clientes"),
    "decline": ("Declining diplomatically", "Rechazos diplomáticos"),
    "business_case": ("Business cases", "Casos de negocio"),
    "budget_memo": ("Budget memos", "Memorandos de presupuesto"),
    "proposal": ("Strategic recommendations", "Recomendaciones estratégicas"),
    "announcement": ("Announcements", "Comunicados"),
}

# Related categories are used when every letter of the chosen type has been shown.
GROUPS = {
    "correspondence": ["introduction", "follow_up", "request"],
    "meetings": ["meeting_invitation", "meeting_minutes"],
    "suppliers": ["supplier", "negotiation", "complaint"],
    "reporting": ["update", "kpi_report", "executive_summary", "incident_report"],
    "clients": ["apology", "decline"],
    "leadership": ["business_case", "budget_memo", "proposal", "announcement"],
}
GROUP_OF = {cat: g for g, cats in GROUPS.items() for cat in cats}


def _valid(data) -> list[dict]:
    if not isinstance(data, dict) or int(data.get("schema", 0)) != SCHEMA:
        return []
    letters = []
    for item in data.get("letters", []):
        if isinstance(item, dict) and item.get("id") and item.get("paragraphs") and item.get("category") in CATEGORIES:
            letters.append(item)
    return letters


@lru_cache(maxsize=1)
def bundled_letters() -> list[dict]:
    return _valid(json.loads(BUNDLED.read_text(encoding="utf-8")))


def _cache_path() -> Path:
    return data_dir() / "letters_cache.json"


def _read_cache() -> tuple[list[dict], float]:
    try:
        raw = json.loads(_cache_path().read_text(encoding="utf-8"))
        return _valid(raw.get("data")), float(raw.get("fetched_at", 0))
    except (OSError, ValueError, AttributeError):
        return [], 0.0


def _download() -> list[dict]:
    import httpx

    r = httpx.get(LETTERS_URL, timeout=15.0, follow_redirects=True, headers={"User-Agent": "ProfesorDeLenguas/1.0"})
    r.raise_for_status()
    data = r.json()
    letters = _valid(data)
    if letters:
        try:
            _cache_path().write_text(json.dumps({"fetched_at": time.time(), "data": data}, ensure_ascii=False), encoding="utf-8")
        except OSError:
            pass
    return letters


def load_letters(force: bool = False) -> tuple[list[dict], str]:
    """Blocking. Returns (letters, source) where source is "online", "cache" or "bundled".

    Uses the cached online copy when it is recent, downloads otherwise, and always
    falls back to the bundled library. Letters from all sources are merged by id.
    """
    cached, fetched_at = _read_cache()
    source = "cache" if cached else "bundled"
    online: list[dict] = []
    if force or not cached or time.time() - fetched_at > REFRESH_SECONDS:
        try:
            online = _download()
            if online:
                source = "online"
        except Exception:  # noqa: BLE001 - offline or GitHub unavailable: use what we have
            online = []
    merged: dict[str, dict] = {}
    for letter in bundled_letters() + cached + online:
        merged[letter["id"]] = letter
    return list(merged.values()), source


def pick_next(letters: list[dict], category: str, seen: set[str], rng: random.Random | None = None) -> tuple[dict | None, bool]:
    """Next letter not yet seen: same category first, then related categories, then any.

    Returns (letter, is_related_type). When everything has been seen, the cycle restarts
    (the caller's `seen` set is cleared for that category).
    """
    rng = rng or random.Random()
    if not letters:
        return None, False

    def pool(cats: set[str] | None) -> list[dict]:
        return [l for l in letters if (cats is None or l["category"] in cats) and l["id"] not in seen]

    if category == "any" or category not in CATEGORIES:
        candidates = pool(None)
        if not candidates:
            seen.clear()
            candidates = pool(None)
        return rng.choice(candidates), False
    same = pool({category})
    if same:
        return rng.choice(same), False
    related = pool(set(GROUPS.get(GROUP_OF.get(category, ""), [])) - {category})
    if related:
        return rng.choice(related), True
    # Everything relevant has been shown: restart with the chosen category.
    for l in letters:
        if l["category"] == category:
            seen.discard(l["id"])
    same = pool({category})
    if same:
        return rng.choice(same), False
    return rng.choice(letters), True


def letter_text(letter: dict) -> str:
    parts = [letter.get("greeting", "")] + [p["text"] for p in letter["paragraphs"]] + [letter.get("closing", ""), letter.get("signature", "")]
    return "\n\n".join(p for p in parts if p)


def split_with_phrases(text: str, phrases: list[str]) -> list[tuple[str, int | None]]:
    """Split `text` into segments, marking the ones that match a key phrase (index into `phrases`).

    Matching is case-sensitive and prefers longer phrases when two overlap.
    """
    spans: list[tuple[int, int, int]] = []
    order = sorted(range(len(phrases)), key=lambda i: -len(phrases[i]))
    taken = [False] * len(text)
    for i in order:
        ph = phrases[i]
        if not ph:
            continue
        for m in re.finditer(re.escape(ph), text):
            s, e = m.start(), m.end()
            if not any(taken[s:e]):
                spans.append((s, e, i))
                for k in range(s, e):
                    taken[k] = True
                break  # highlight the first occurrence only
    spans.sort()
    out: list[tuple[str, int | None]] = []
    pos = 0
    for s, e, i in spans:
        if s > pos:
            out.append((text[pos:s], None))
        out.append((text[s:e], i))
        pos = e
    if pos < len(text):
        out.append((text[pos:], None))
    return out
