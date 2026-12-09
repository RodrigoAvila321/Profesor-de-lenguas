"""Mandarin Chinese course: bundled data, pinyin helpers, stroke checking, review deck and screens."""

import asyncio
import random
import re
from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from profesor.config import Settings
from profesor.db import Database
from profesor.services import zh
from profesor.services.ai import Tutor
from profesor.ui import hanzi
from profesor.ui.views import VIEW_CLASSES
from profesor.ui.views.zh_base import ZhBaseView, course_progress, next_char_lesson

ZH_VIEWS = ["language", "zh_home", "zh_pinyin", "zh_strokes", "zh_radicals", "zh_chars", "zh_words", "zh_review"]
HAN = re.compile(r"[㐀-鿿]")


# ---------------------------------------------------------------------------
# Bundled data
# ---------------------------------------------------------------------------


def test_hsk1_has_300_characters_with_spanish_and_strokes():
    chars = zh.chars()
    assert len(chars) == 300
    assert len({c["c"] for c in chars}) == 300
    for c in chars:
        assert c["es"].strip(), c["c"]
        assert re.fullmatch(r"[a-zü]+", zh.strip_tones(c["py"])) and len(zh.tones_of(c["py"])) <= 1, c
        data = zh.stroke_data(c["c"])
        assert data, f"no stroke data for {c['c']}"
        assert len(data["s"]) == len(data["m"]) == c["strokes"]
        assert 1 <= c["lesson"] <= 50


def test_character_lessons_are_six_each_and_cover_every_character():
    lessons = zh.char_lessons()
    assert len(lessons) == 50
    assert all(len(lesson) == 6 for lesson in lessons)
    assert sum(len(lesson) for lesson in lessons) == 300
    # The route starts with the simplest characters.
    assert [c["c"] for c in lessons[0]] == list("一二三十八七")


def test_hsk1_has_500_words_with_spanish_and_known_characters():
    words = zh.words()
    assert len(words) == 500
    assert len({w["id"] for w in words}) == 500
    known = {c["c"] for c in zh.chars()}
    for w in words:
        assert w["es"].strip(), w["id"]
        assert w["py"].strip(), w["id"]
        assert set(w["chars"]) <= known, w
        assert zh.word_info(w["id"]) is w
    assert len(zh.word_lessons()) == 50


def test_course_sections_are_complete():
    c = zh.course()
    assert len(c["tones"]) == 5
    assert len(c["initials"]) == 23 and len(c["finals"]) == 23
    assert len(c["strokes"]) == 8 and len(c["stroke_rules"]) == 7
    for s in c["strokes"]:
        data = zh.stroke_data(s["char"])
        assert data and 0 <= s["index"] < len(data["s"]), s
    for r in c["stroke_rules"]:
        assert zh.stroke_data(r["char"]), r
    assert len(c["radicals"]) == 48
    for r in c["radicals"]:
        assert r["es"] and r["hint"], r
        assert zh.stroke_data(r["r"]) or zh.stroke_data(r["full"]), r
    for d in c["tone_drills"]:
        assert len(d["pinyin"]) == 4
        assert [zh.syllable_tone(p) for p in d["pinyin"]] == [1, 2, 3, 4]
        assert any(d["chars"])


def test_sentences_use_hsk1_characters_and_rebuild_the_text():
    known = {c["c"] for c in zh.chars()}
    sentences = zh.course()["sentences"]
    assert len(sentences) == 50
    for s in sentences:
        assert "".join(t["t"] for t in s["tokens"]) == s["zh"]
        assert s["es"].strip()
        assert set(HAN.findall(s["zh"])) <= known, s["zh"]
        assert 1 <= s["need_lesson"] <= 50


def test_etymology_text_is_spanish_and_never_empty_for_compounds():
    hao = zh.char_info("好")
    assert hao["parts"] == ["女", "子"]
    assert zh.etymology_text(hao).startswith("Ideograma")
    ma = zh.char_info("妈")
    assert "aporta el significado" in zh.etymology_text(ma)
    assert "abstracta" in zh.etymology_text(zh.char_info("一"))


# ---------------------------------------------------------------------------
# Pinyin helpers
# ---------------------------------------------------------------------------


def test_pinyin_tone_helpers():
    assert zh.tones_of("nǐhǎo") == [3, 3]
    assert zh.syllable_tone("ma") == 0
    assert zh.retone("nǐhǎo", [2, 3]) == "níhǎo"
    assert zh.strip_tones("lǜsè") == "lüse"
    variants = zh.pinyin_variants("xuéshēng", 3, random.Random(1))
    assert len(variants) == 3 and "xuéshēng" not in variants
    assert all(zh.strip_tones(v) == "xuesheng" for v in variants)


# ---------------------------------------------------------------------------
# Stroke checking
# ---------------------------------------------------------------------------


def _median(ch: str, k: int) -> list[tuple[float, float]]:
    return [(float(x), float(y)) for x, y in zh.stroke_data(ch)["m"][k]]


def _jitter(points, rng, amount=18.0):
    return [(x + rng.uniform(-amount, amount), y + rng.uniform(-amount, amount)) for x, y in points]


@pytest.mark.parametrize("ch", ["一", "十", "人", "口", "好", "我", "国", "谢"])
def test_each_stroke_matches_its_own_median(ch):
    rng = random.Random(7)
    medians = zh.stroke_data(ch)["m"]
    for k in range(len(medians)):
        pts = zh.resample(_jitter(_median(ch, k), rng), 20)
        assert zh.stroke_matches(pts, medians, k, leniency=1.1, outline_visible=True).is_match, (ch, k)


def test_reversed_stroke_is_rejected_as_backwards():
    medians = zh.stroke_data("一")["m"]
    res = zh.stroke_matches(list(reversed(_median("一", 0))), medians, 0)
    assert not res.is_match and res.backwards


def test_wrong_stroke_is_rejected():
    medians = zh.stroke_data("十")["m"]
    assert not zh.stroke_matches(_median("十", 1), medians, 0).is_match  # vertical drawn first
    assert not zh.stroke_matches([(100.0, 100.0), (120.0, 110.0)], medians, 0).is_match  # a tiny scribble


def test_screen_and_data_coordinates_round_trip():
    x, y = zh.to_screen(512, 388, 256)
    assert zh.to_data(x, y, 256) == pytest.approx((512, 388))


def test_hanzi_pad_quiz_counts_mistakes_and_gives_hint():
    events = []
    pad = hanzi.HanziPad("十", size=256, on_event=lambda ev, info: events.append((ev, info)))
    pad.start_quiz()
    for _ in range(3):
        assert not pad.submit_stroke(_median("十", 1))
    assert pad.hinting and pad.mistakes == 3
    assert any(ev == "stroke_bad" and info["hint"] for ev, info in events)
    assert pad.submit_stroke(_median("十", 0))
    assert pad.submit_stroke(_median("十", 1))
    assert events[-1] == ("complete", {"mistakes": 3, "total": 2})


def test_hanzi_pad_trace_without_mistakes():
    events = []
    pad = hanzi.HanziPad("好", on_event=lambda ev, info: events.append(ev))
    pad.start_trace()
    for k in range(pad.n):
        assert pad.submit_stroke(_median("好", k))
    assert events.count("stroke_ok") == 6 and events[-1] == "complete" and pad.mistakes == 0


# ---------------------------------------------------------------------------
# Review deck (database)
# ---------------------------------------------------------------------------


@pytest.fixture
def db(tmp_path):
    return Database(tmp_path / "zh.db")


def test_review_deck_leitner_intervals(db):
    today = date(2026, 12, 1)
    assert db.zh_learn("char", "好", today)
    assert not db.zh_learn("char", "好", today)
    assert db.zh_due_count(today) == 0
    tomorrow = today + timedelta(days=1)
    due = db.zh_due(tomorrow)
    assert [(d["kind"], d["item"]) for d in due] == [("char", "好")]
    db.zh_review("char", "好", True, tomorrow)
    row = db.zh_learned("char")["好"]
    assert row["box"] == 2 and row["next_review"] == (tomorrow + timedelta(days=2)).isoformat()
    db.zh_review("char", "好", False, tomorrow)
    row = db.zh_learned("char")["好"]
    assert row["box"] == 1 and row["lapses"] == 1


def test_progress_merges_lists_and_keeps_best_scores(db):
    db.zh_update_progress("pinyin", seen=["tones"], best_tone=6)
    db.zh_update_progress("pinyin", seen=["tones", "finals"], best_tone=4)
    assert db.zh_progress()["pinyin"] == {"seen": ["tones", "finals"], "best_tone": 6}


def test_chinese_activity_is_separate_from_english(db):
    db.record_activity("reading", "library", "A text", 5)
    db.zh_log("chars", "Carácter aprendido: 好 (hǎo)", {"mistakes": 0})
    assert [a["title"] for a in db.recent_activities(language="zh")] == ["Carácter aprendido: 好 (hǎo)"]
    assert [a["title"] for a in db.recent_activities(language="en")] == ["A text"]
    db.zh_learn("word", "你好")
    db.reset()
    assert db.zh_learned("word") == {} and db.zh_progress() == {}


def test_course_progress_and_next_lesson(db):
    for c in zh.char_lessons()[0]:
        db.zh_learn("char", c["c"])
    prog = course_progress(db)
    assert prog["n_chars"] == 6 and prog["chars"] == pytest.approx(6 / 300)
    assert next_char_lesson(prog["learned_chars"]) == 2


# ---------------------------------------------------------------------------
# Screens in Chinese mode
# ---------------------------------------------------------------------------


class FakePage:
    width = 1200
    web = False

    def run_task(self, *args, **kwargs):
        return None

    def show_dialog(self, *args):
        pass

    def pop_dialog(self):
        pass

    def update(self):
        pass


@pytest.fixture
def app(tmp_path, monkeypatch):
    played: list[str] = []

    async def fake_play(self, text, slow=False):
        played.append(text)

    async def no_sleep(*_a, **_k):
        return None

    monkeypatch.setattr(ZhBaseView, "play_zh", fake_play)
    monkeypatch.setattr(hanzi.asyncio, "sleep", no_sleep)
    settings = Settings(language="zh")

    async def noop(*a, **k):
        return None

    return SimpleNamespace(page=FakePage(), settings=settings, db=Database(tmp_path / "ui.db"), tutor=Tutor(settings), news_cache=[],
                           is_web=False, go=noop, scroll_top=noop, player=None, reset_view=lambda k: None,
                           check_updates=lambda _=None: None, language="zh", set_language=noop,
                           home_key=lambda: "zh_home", reset_all_views=lambda keep=(): None,
                           save_settings=lambda s: None, played=played)


@pytest.mark.parametrize("key", ZH_VIEWS)
def test_chinese_views_render(app, key):
    view = VIEW_CLASSES[key](app)
    view.prepare()
    assert view.root.controls


def test_characters_view_learns_after_writing_from_memory(app):
    view = VIEW_CLASSES["zh_chars"](app)
    view.prepare()
    assert view._char()["c"] == "一"
    asyncio.run(view._on_complete("trace", 0))
    assert view.step == 3
    asyncio.run(view._on_complete("quiz", 1))
    assert view.step == 4 and "一" in app.db.zh_learned("char")
    asyncio.run(view._next_char())
    assert view._char()["c"] == "二"


def test_review_session_grades_characters_and_words(app):
    yesterday = date.today() - timedelta(days=1)
    app.db.zh_learn("char", "十", yesterday)
    app.db.zh_learn("word", zh.words()[0]["id"], yesterday)
    view = VIEW_CLASSES["zh_review"](app)
    view.prepare()
    asyncio.run(view._start("due"))
    assert len(view.session["items"]) == 2
    for _ in range(2):
        it = view._item()
        if it["kind"] == "char":
            asyncio.run(view._on_char_done("quiz", 0))
        else:
            view._on_word_answer(False)
        asyncio.run(view._next())
    assert view.session["ok"] == 1
    assert app.db.zh_learned("char")["十"]["box"] == 2
    assert app.db.zh_learned("word")[zh.words()[0]["id"]]["box"] == 1
    assert app.db.recent_activities(language="zh")[0]["title"] == "Repaso diario"


def test_pinyin_drill_saves_best_score(app):
    view = VIEW_CLASSES["zh_pinyin"](app)
    view.prepare(section="practice")
    for kind in ("tone", "listen"):
        asyncio.run(view._start_drill(kind))
        for _ in range(10):
            r = view.drill["round"]
            assert 0 <= r["answer"] < len(r["options"])
            view._on_answer(True)
            asyncio.run(view._next_round())
    prog = app.db.zh_progress()["pinyin"]
    assert prog["best_tone"] == 10 and prog["best_listen"] == 10


def test_word_quiz_adds_words_to_review_deck(app):
    view = VIEW_CLASSES["zh_words"](app)
    view.prepare()
    asyncio.run(view._start_word_quiz())
    total = len(view.quiz["items"])
    for _ in range(total):
        view._on_answer(True)
        asyncio.run(view._next())
    assert len(app.db.zh_learned("word")) == total


def test_radical_quiz_runs_to_the_end(app):
    view = VIEW_CLASSES["zh_radicals"](app)
    view.prepare()
    asyncio.run(view._start_quiz())
    for _ in range(10):
        view._on_answer(True)
        view._next()
    assert app.db.zh_progress()["radicals"]["best_quiz"] == 10
