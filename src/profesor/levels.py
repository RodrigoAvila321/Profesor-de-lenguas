"""CEFR levels, the adaptive placement test engine and level progression rules."""

from __future__ import annotations

import random
from dataclasses import dataclass, field

LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]
SKILLS = ["reading", "listening", "speaking", "writing"]
QUESTION_SKILLS = ["grammar", "vocabulary", "reading", "listening"]

LEVEL_NAMES = {
    "A1": ("Beginner", "Principiante"),
    "A2": ("Elementary", "Básico"),
    "B1": ("Intermediate", "Intermedio"),
    "B2": ("Upper intermediate", "Intermedio alto"),
    "C1": ("Advanced", "Avanzado"),
    "C2": ("Proficient", "Dominio"),
}

SKILL_NAMES = {
    "reading": ("Reading", "Lectura"),
    "listening": ("Listening", "Comprensión auditiva"),
    "speaking": ("Speaking", "Expresión oral"),
    "writing": ("Writing", "Expresión escrita"),
    "grammar": ("Grammar", "Gramática"),
    "vocabulary": ("Vocabulary", "Vocabulario"),
}


def level_index(level: str) -> int:
    return LEVELS.index(level) if level in LEVELS else 0


def clamp_level(idx: int) -> str:
    return LEVELS[max(0, min(len(LEVELS) - 1, idx))]


# ---------------------------------------------------------------------------
# Placement test
# ---------------------------------------------------------------------------

BLOCK_SIZE = 4  # questions asked per level before deciding pass/fail
PASS_MARK = 3  # correct answers in a block needed to pass that level
START_LEVEL = 1  # A2


@dataclass
class Answer:
    question_id: str
    level: str
    skill: str
    correct: bool


@dataclass
class PlacementEngine:
    """Staircase test: answer a block of questions per level, go up on pass, down on fail.

    Each level is decided at most once, so the test always ends after at most
    len(LEVELS) blocks.
    """

    questions: list[dict]
    rng: random.Random = field(default_factory=random.Random)
    current: int = START_LEVEL
    answers: list[Answer] = field(default_factory=list)
    decided: dict[int, bool] = field(default_factory=dict)  # level idx -> passed?
    finished: bool = False
    _block: list[Answer] = field(default_factory=list)
    _asked: set[str] = field(default_factory=set)
    _pending: dict | None = None

    def __post_init__(self):
        self._by_level: dict[int, list[dict]] = {i: [] for i in range(len(LEVELS))}
        for q in self.questions:
            self._by_level[level_index(q["level"])].append(q)
        for pool in self._by_level.values():
            self.rng.shuffle(pool)

    @property
    def max_questions(self) -> int:
        return BLOCK_SIZE * len(LEVELS)

    def next_question(self) -> dict | None:
        if self.finished:
            return None
        if self._pending is not None:
            return self._pending
        pool = [q for q in self._by_level[self.current] if q["id"] not in self._asked]
        if not pool:
            # Not enough questions to finish the block: decide with what we have.
            self._decide_block()
            return self.next_question()
        # Rotate skills inside a block so each block mixes question types.
        used = {a.skill for a in self._block}
        pool.sort(key=lambda q: q["skill"] in used)
        self._pending = pool[0]
        return self._pending

    def answer(self, question: dict, choice_index: int | None) -> bool:
        """Record an answer. choice_index=None means the question was skipped (counts as wrong)."""
        correct = choice_index is not None and choice_index == question["answer"]
        a = Answer(question["id"], question["level"], question["skill"], correct)
        self.answers.append(a)
        self._block.append(a)
        self._asked.add(question["id"])
        self._pending = None
        if len(self._block) >= BLOCK_SIZE:
            self._decide_block()
        return correct

    def _decide_block(self) -> None:
        if not self._block:
            # Empty pool at this level: treat as failed so we never loop.
            passed = False
        else:
            needed = PASS_MARK if len(self._block) >= BLOCK_SIZE else max(1, round(len(self._block) * PASS_MARK / BLOCK_SIZE))
            passed = sum(a.correct for a in self._block) >= needed
        self.decided[self.current] = passed
        self._block = []
        nxt = self.current + 1 if passed else self.current - 1
        if nxt < 0 or nxt >= len(LEVELS) or nxt in self.decided:
            self.finished = True
        else:
            self.current = nxt

    @property
    def progress(self) -> float:
        if self.finished:
            return 1.0
        return min(0.95, len(self.answers) / (BLOCK_SIZE * 4))

    def overall_level(self) -> str:
        passed = [i for i, ok in self.decided.items() if ok]
        return clamp_level(max(passed)) if passed else "A1"

    def skill_levels(self) -> dict[str, str]:
        """Per-skill estimate: the overall level nudged by how that skill did vs. the average."""
        overall = level_index(self.overall_level())
        if not self.answers:
            return {s: LEVELS[overall] for s in QUESTION_SKILLS}
        overall_acc = sum(a.correct for a in self.answers) / len(self.answers)
        result = {}
        for skill in QUESTION_SKILLS:
            items = [a for a in self.answers if a.skill == skill]
            if not items:
                result[skill] = LEVELS[overall]
                continue
            acc = sum(a.correct for a in items) / len(items)
            delta = max(-1, min(1, round((acc - overall_acc) * 2.5)))
            result[skill] = clamp_level(overall + delta)
        return result


def combine_placement(
    question_levels: dict[str, str],
    writing_level: str | None = None,
    speaking_level: str | None = None,
) -> dict[str, str]:
    """Map placement results onto the four trained skills."""
    g = level_index(question_levels.get("grammar", "A1"))
    v = level_index(question_levels.get("vocabulary", "A1"))
    base = (g + v) // 2
    levels = {
        "reading": question_levels.get("reading", LEVELS[base]),
        "listening": question_levels.get("listening", LEVELS[base]),
        "writing": writing_level or LEVELS[base],
        # When not measured, speaking usually lags one level behind receptive skills.
        "speaking": speaking_level or clamp_level(base - 1),
    }
    return levels


# ---------------------------------------------------------------------------
# Progress after each activity
# ---------------------------------------------------------------------------

LEVEL_UP_AT = 100
POINTS_AFTER_LEVEL_UP = 30
POINTS_AFTER_LEVEL_DOWN = 60

FEEDBACK_POINTS = {
    # Reading self-assessment
    "easy": 15,
    "ok": 8,
    "hard": -10,
    # Listening self-assessment
    "understood": 12,
    "partly": 4,
    "not_understood": -10,
}


def points_for_quiz(correct: int, total: int) -> int:
    if total <= 0:
        return 0
    ratio = correct / total
    if ratio >= 0.99:
        return 10
    if ratio >= 0.66:
        return 5
    if ratio >= 0.34:
        return 0
    return -6


def points_for_ai_estimate(current: str, estimated: str | None, score: int | None = None) -> int:
    """Writing/speaking: compare the level the AI saw with the learner's current level."""
    pts = 0
    if estimated in LEVELS:
        diff = level_index(estimated) - level_index(current)
        pts += 25 if diff > 0 else (10 if diff == 0 else -15)
    if score is not None:
        if score >= 85:
            pts += 5
        elif score < 50:
            pts -= 5
    return pts


def apply_points(level: str, points: int, delta: int) -> tuple[str, int, int]:
    """Return (new_level, new_points, level_change) after adding `delta` points."""
    idx = level_index(level)
    points += delta
    change = 0
    if points >= LEVEL_UP_AT:
        if idx < len(LEVELS) - 1:
            idx += 1
            change = 1
            points = POINTS_AFTER_LEVEL_UP
        else:
            points = LEVEL_UP_AT - 1
    elif points < 0:
        if idx > 0:
            idx -= 1
            change = -1
            points = POINTS_AFTER_LEVEL_DOWN
        else:
            points = 0
    return LEVELS[idx], points, change


# ---------------------------------------------------------------------------
# Text difficulty estimate (for real news articles)
# ---------------------------------------------------------------------------


def _syllables(word: str) -> int:
    word = word.lower().strip(".,;:!?\"'()[]")
    if not word:
        return 0
    vowels = "aeiouy"
    count, prev = 0, False
    for ch in word:
        is_v = ch in vowels
        if is_v and not prev:
            count += 1
        prev = is_v
    if word.endswith("e") and count > 1 and not word.endswith("le"):
        count -= 1
    return max(1, count)


def estimate_text_level(text: str) -> str:
    """Rough CEFR estimate from the Flesch-Kincaid grade of the text."""
    import re

    sentences = [s for s in re.split(r"[.!?]+\s", text) if s.strip()]
    words = re.findall(r"[A-Za-z']+", text)
    if not sentences or not words:
        return "B1"
    syl = sum(_syllables(w) for w in words)
    grade = 0.39 * (len(words) / len(sentences)) + 11.8 * (syl / len(words)) - 15.59
    if grade < 3:
        return "A1"
    if grade < 5:
        return "A2"
    if grade < 8:
        return "B1"
    if grade < 11:
        return "B2"
    if grade < 14:
        return "C1"
    return "C2"
