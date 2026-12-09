"""Local SQLite storage: levels per skill, activity history, vocabulary notebook."""

from __future__ import annotations

import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path

from . import levels as lv
from .config import data_dir

SCHEMA = """
CREATE TABLE IF NOT EXISTS profile (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS skill_levels (
    skill TEXT PRIMARY KEY,
    level TEXT NOT NULL,
    points INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS activities (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    day TEXT NOT NULL,
    skill TEXT NOT NULL,
    kind TEXT NOT NULL,
    title TEXT NOT NULL,
    level TEXT NOT NULL,
    points_delta INTEGER NOT NULL DEFAULT 0,
    result TEXT NOT NULL DEFAULT '{}'
);
CREATE TABLE IF NOT EXISTS vocab (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    word TEXT NOT NULL UNIQUE COLLATE NOCASE,
    translation TEXT NOT NULL DEFAULT '',
    definition TEXT NOT NULL DEFAULT '',
    example TEXT NOT NULL DEFAULT '',
    source TEXT NOT NULL DEFAULT '',
    box INTEGER NOT NULL DEFAULT 1,
    next_review TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS zh_items (
    key TEXT PRIMARY KEY,
    kind TEXT NOT NULL,
    box INTEGER NOT NULL DEFAULT 1,
    next_review TEXT NOT NULL,
    learned_at TEXT NOT NULL,
    reviews INTEGER NOT NULL DEFAULT 0,
    lapses INTEGER NOT NULL DEFAULT 0
);
"""

# Activities of the Chinese course are stored with this skill name; they never touch the
# English skill levels.
ZH_SKILL = "zh"

# Leitner boxes: days until the next review for each box.
BOX_INTERVALS = {1: 1, 2: 2, 3: 4, 4: 8, 5: 16}


class Database:
    def __init__(self, path: Path | None = None):
        self.path = path or data_dir() / "progress.db"
        self._lock = threading.Lock()
        with self._conn() as c:
            c.executescript(SCHEMA)

    @contextmanager
    def _conn(self):
        with self._lock:
            conn = sqlite3.connect(self.path)
            conn.row_factory = sqlite3.Row
            try:
                yield conn
                conn.commit()
            finally:
                conn.close()

    # -- profile ------------------------------------------------------------
    def get(self, key: str, default=None):
        with self._conn() as c:
            row = c.execute("SELECT value FROM profile WHERE key=?", (key,)).fetchone()
        return json.loads(row["value"]) if row else default

    def set(self, key: str, value) -> None:
        with self._conn() as c:
            c.execute(
                "INSERT INTO profile(key, value) VALUES(?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, json.dumps(value)),
            )

    @property
    def placement_done(self) -> bool:
        return bool(self.get("placement_done", False))

    # -- levels -------------------------------------------------------------
    def get_levels(self) -> dict[str, dict]:
        with self._conn() as c:
            rows = c.execute("SELECT skill, level, points FROM skill_levels").fetchall()
        data = {r["skill"]: {"level": r["level"], "points": r["points"]} for r in rows}
        for s in lv.SKILLS:
            data.setdefault(s, {"level": "A1", "points": 0})
        return data

    def level_of(self, skill: str) -> str:
        return self.get_levels()[skill]["level"]

    def overall_level(self) -> str:
        idx = [lv.level_index(v["level"]) for v in self.get_levels().values()]
        return lv.LEVELS[round(sum(idx) / len(idx))] if idx else "A1"

    def set_levels(self, levels: dict[str, str]) -> None:
        now = datetime.now().isoformat(timespec="seconds")
        with self._conn() as c:
            for skill, level in levels.items():
                c.execute(
                    "INSERT INTO skill_levels(skill, level, points, updated_at) VALUES(?, ?, 20, ?) "
                    "ON CONFLICT(skill) DO UPDATE SET level=excluded.level, points=20, updated_at=excluded.updated_at",
                    (skill, level, now),
                )

    # -- activities ---------------------------------------------------------
    def record_activity(
        self, skill: str, kind: str, title: str, delta: int, result: dict | None = None
    ) -> dict:
        """Store an activity and move the skill's progress. Returns level info incl. change (-1/0/1)."""
        current = self.get_levels()[skill]
        new_level, new_points, change = lv.apply_points(current["level"], current["points"], delta)
        now = datetime.now()
        with self._conn() as c:
            c.execute(
                "INSERT INTO activities(ts, day, skill, kind, title, level, points_delta, result) "
                "VALUES(?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    now.isoformat(timespec="seconds"),
                    now.date().isoformat(),
                    skill,
                    kind,
                    title[:200],
                    current["level"],
                    delta,
                    json.dumps(result or {}, ensure_ascii=False),
                ),
            )
            c.execute(
                "INSERT INTO skill_levels(skill, level, points, updated_at) VALUES(?, ?, ?, ?) "
                "ON CONFLICT(skill) DO UPDATE SET level=excluded.level, points=excluded.points, "
                "updated_at=excluded.updated_at",
                (skill, new_level, new_points, now.isoformat(timespec="seconds")),
            )
        return {"level": new_level, "points": new_points, "change": change, "previous": current["level"]}

    def recent_activities(self, limit: int = 10, language: str = "en") -> list[dict]:
        op = "=" if language == "zh" else "!="
        with self._conn() as c:
            rows = c.execute(
                f"SELECT ts, skill, kind, title, level, points_delta, result FROM activities WHERE skill {op} ? "
                "ORDER BY id DESC LIMIT ?",
                (ZH_SKILL, limit),
            ).fetchall()
        return [dict(r) for r in rows]

    def activity_counts(self) -> dict[str, int]:
        with self._conn() as c:
            rows = c.execute("SELECT skill, COUNT(*) AS n FROM activities GROUP BY skill").fetchall()
        counts = {s: 0 for s in lv.SKILLS}
        counts.update({r["skill"]: r["n"] for r in rows})
        return counts

    def streak(self, today: date | None = None) -> int:
        today = today or date.today()
        with self._conn() as c:
            days = {r["day"] for r in c.execute("SELECT DISTINCT day FROM activities").fetchall()}
        streak = 0
        cursor = today if today.isoformat() in days else today - timedelta(days=1)
        while cursor.isoformat() in days:
            streak += 1
            cursor -= timedelta(days=1)
        return streak

    def sessions_since(self, since: date) -> int:
        with self._conn() as c:
            row = c.execute(
                "SELECT COUNT(*) AS n FROM activities WHERE day >= ? AND kind != 'placement' AND skill != ?",
                (since.isoformat(), ZH_SKILL),
            ).fetchone()
        return int(row["n"])

    def seen_titles(self, skill: str) -> set[str]:
        with self._conn() as c:
            rows = c.execute("SELECT title FROM activities WHERE skill=?", (skill,)).fetchall()
        return {r["title"] for r in rows}

    # -- vocabulary ---------------------------------------------------------
    def add_word(self, word: str, translation: str = "", definition: str = "", example: str = "", source: str = "") -> bool:
        word = word.strip()
        if not word:
            return False
        now = datetime.now()
        with self._conn() as c:
            cur = c.execute(
                "INSERT OR IGNORE INTO vocab(word, translation, definition, example, source, box, next_review, created_at) "
                "VALUES(?, ?, ?, ?, ?, 1, ?, ?)",
                (word, translation, definition, example, source[:200], now.date().isoformat(), now.isoformat(timespec="seconds")),
            )
            return cur.rowcount > 0

    def words(self) -> list[dict]:
        with self._conn() as c:
            rows = c.execute("SELECT * FROM vocab ORDER BY created_at DESC").fetchall()
        return [dict(r) for r in rows]

    def due_words(self, today: date | None = None) -> list[dict]:
        today = (today or date.today()).isoformat()
        with self._conn() as c:
            rows = c.execute(
                "SELECT * FROM vocab WHERE next_review <= ? ORDER BY box, next_review", (today,)
            ).fetchall()
        return [dict(r) for r in rows]

    def review_word(self, word_id: int, knew_it: bool, today: date | None = None) -> None:
        today = today or date.today()
        with self._conn() as c:
            row = c.execute("SELECT box FROM vocab WHERE id=?", (word_id,)).fetchone()
            if not row:
                return
            box = min(5, row["box"] + 1) if knew_it else 1
            nxt = today + timedelta(days=BOX_INTERVALS[box])
            c.execute("UPDATE vocab SET box=?, next_review=? WHERE id=?", (box, nxt.isoformat(), word_id))

    def delete_word(self, word_id: int) -> None:
        with self._conn() as c:
            c.execute("DELETE FROM vocab WHERE id=?", (word_id,))

    # -- Mandarin Chinese ---------------------------------------------------
    def zh_learn(self, kind: str, key: str, today: date | None = None) -> bool:
        """Add a character ("char") or word ("word") to the review deck. False if already there."""
        today = today or date.today()
        with self._conn() as c:
            cur = c.execute(
                "INSERT OR IGNORE INTO zh_items(key, kind, box, next_review, learned_at) VALUES(?, ?, 1, ?, ?)",
                (f"{kind}:{key}", kind, (today + timedelta(days=1)).isoformat(), datetime.now().isoformat(timespec="seconds")),
            )
            return cur.rowcount > 0

    def zh_learned(self, kind: str) -> dict[str, dict]:
        with self._conn() as c:
            rows = c.execute("SELECT * FROM zh_items WHERE kind=?", (kind,)).fetchall()
        return {r["key"].split(":", 1)[1]: dict(r) for r in rows}

    def zh_due(self, today: date | None = None, limit: int = 20) -> list[dict]:
        today = (today or date.today()).isoformat()
        with self._conn() as c:
            rows = c.execute(
                "SELECT * FROM zh_items WHERE next_review <= ? ORDER BY box, next_review LIMIT ?", (today, limit)
            ).fetchall()
        out = []
        for r in rows:
            item = dict(r)
            item["item"] = item["key"].split(":", 1)[1]
            out.append(item)
        return out

    def zh_due_count(self, today: date | None = None) -> int:
        today = (today or date.today()).isoformat()
        with self._conn() as c:
            return int(c.execute("SELECT COUNT(*) AS n FROM zh_items WHERE next_review <= ?", (today,)).fetchone()["n"])

    def zh_review(self, kind: str, key: str, ok: bool, today: date | None = None) -> None:
        today = today or date.today()
        full = f"{kind}:{key}"
        with self._conn() as c:
            row = c.execute("SELECT box FROM zh_items WHERE key=?", (full,)).fetchone()
            if not row:
                return
            box = min(5, row["box"] + 1) if ok else 1
            nxt = today + timedelta(days=BOX_INTERVALS[box])
            c.execute(
                "UPDATE zh_items SET box=?, next_review=?, reviews=reviews+1, lapses=lapses+? WHERE key=?",
                (box, nxt.isoformat(), 0 if ok else 1, full),
            )

    def zh_progress(self) -> dict:
        return self.get("zh_progress", {}) or {}

    def zh_update_progress(self, section: str, **values) -> dict:
        """Merge values into one section of the course progress (lists are merged as sets)."""
        data = self.zh_progress()
        sec = dict(data.get(section, {}))
        for k, v in values.items():
            if isinstance(v, (list, set, tuple)):
                merged = list(dict.fromkeys(list(sec.get(k, [])) + list(v)))
                sec[k] = merged
            elif k.startswith("best_") and isinstance(v, (int, float)):
                sec[k] = max(v, sec.get(k, 0))
            else:
                sec[k] = v
        data[section] = sec
        self.set("zh_progress", data)
        return sec

    def zh_log(self, kind: str, title: str, result: dict | None = None) -> None:
        now = datetime.now()
        with self._conn() as c:
            c.execute(
                "INSERT INTO activities(ts, day, skill, kind, title, level, points_delta, result) "
                "VALUES(?, ?, ?, ?, ?, 'HSK1', 0, ?)",
                (now.isoformat(timespec="seconds"), now.date().isoformat(), ZH_SKILL, kind, title[:200], json.dumps(result or {}, ensure_ascii=False)),
            )

    def reset(self) -> None:
        with self._conn() as c:
            c.executescript(
                "DELETE FROM profile; DELETE FROM skill_levels; DELETE FROM activities; DELETE FROM zh_items;"
            )
