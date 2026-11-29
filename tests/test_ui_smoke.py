"""Build every screen (without a running Flet client) to catch UI construction errors."""

from types import SimpleNamespace

import pytest

from profesor import content
from profesor import levels as lv
from profesor.config import Settings
from profesor.db import Database
from profesor.services.ai import Tutor
from profesor.ui.views import VIEW_CLASSES

WRITING_FB = {
    "estimated_level": "B1", "score": 74, "overall_comment": "Good", "overall_comment_es": "Bien",
    "corrected_text": "I went home.",
    "errors": [{"original": "I go", "correction": "I went", "type": "grammar", "explanation": "Past", "explanation_es": "Pasado"}],
    "vocabulary_upgrades": [{"instead_of": "good", "try": ["great", "superb"], "example": "A great day.", "note_es": "Más expresivo"}],
    "strengths": ["Clear"], "next_steps": ["Review verbs"], "next_steps_es": ["Repasa verbos"],
}
SPEAKING_FB = {
    "estimated_level": "A2", "score": 60, "feedback": "Nice", "feedback_es": "Bien", "corrected_version": "I went.",
    "grammar_issues": [{"original": "I go", "correction": "I went", "explanation": "Past", "explanation_es": "Pasado"}],
    "pronunciation_tips": [{"word": "went", "tip": "Short e", "tip_es": "e corta"}],
    "natural_alternative": "I headed home.", "follow_up_question": "Why?", "follow_up_question_es": "¿Por qué?",
}
EXPLANATION = {
    "simple_explanation": "It is about a market.", "simple_explanation_es": "Trata de un mercado.",
    "key_phrases": [{"phrase": "town centre", "meaning": "middle of town", "meaning_es": "centro"}],
    "sentences": [{"sentence": "There is a market.", "paraphrase": "A market exists.", "translation_es": "Hay un mercado."}],
}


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
def app(tmp_path):
    db = Database(tmp_path / "ui.db")
    db.set_levels({"reading": "B1", "listening": "A2", "speaking": "A2", "writing": "B1"})
    db.set("placement_done", True)
    db.set("study_plan", {"summary": "s", "summary_es": "s", "focus_areas": [{"skill": "speaking", "goal": "g", "goal_es": "g"}],
                          "weekly_plan": [{"day": "Monday", "skill": "reading", "activity": "Read", "activity_es": "Lee", "minutes": 20}]})
    db.record_activity("reading", "library", "A text", 8)
    db.add_word("species", "especie", "a group", "This species...")
    settings = Settings(anthropic_api_key="test", openai_api_key="test")

    async def go(*a, **k):
        return None

    async def scroll_top():
        return None

    return SimpleNamespace(page=FakePage(), settings=settings, db=db, tutor=Tutor(settings), news_cache=[],
                           is_web=False, go=go, scroll_top=scroll_top, player=None, reset_view=lambda k: None)


@pytest.mark.parametrize("key", list(VIEW_CLASSES))
def test_every_view_renders(app, key):
    view = VIEW_CLASSES[key](app)
    view.prepare()
    assert view.root.controls


def test_placement_all_stages(app):
    view = VIEW_CLASSES["placement"](app)
    view.prepare(restart=True)
    view._start()
    q = view.engine.next_question()
    view._answer(q, q["answer"])
    view.stage = "writing"
    view.render()
    view.writing_result = WRITING_FB
    view.engine.finished = True
    view.skill_estimates = view.engine.skill_levels()
    view.stage = "result"
    view.render()
    assert app.db.placement_done


def test_reading_article_and_tools(app):
    view = VIEW_CLASSES["reading"](app)
    view.prepare()
    view.mode = "library"
    view._fill_list()
    item = content.library("A1")[0]
    view.article = None
    view._open_library(item)
    view.article["show_es"] = True
    view.render()
    view._rate("easy")
    assert app.db.activity_counts()["reading"] == 2


def test_listening_lesson_with_explanation(app):
    view = VIEW_CLASSES["listening"](app)
    view.prepare()
    for mode in ("library", "radio", "news"):
        view.mode = mode
        view._fill_list()
    t = content.library("A2")[0]
    view.lesson = {"title": t["title"], "source": "lib", "level": t["level"], "script": " ".join(t["paragraphs"]),
                   "translation_es": " ".join(t["translation_es"]), "questions": t["questions"], "radio": False}
    view._new_lesson_state()
    view.answer = "partly"
    view.explanation = EXPLANATION
    view.render()
    view.lesson = {"title": "Radio", "source": "NPR", "level": "C1", "script": "", "translation_es": "", "questions": [], "radio": True, "audio": b""}
    view._new_lesson_state()
    view.answer = "partly"
    view.render()


def test_speaking_both_modes_and_feedback(app):
    view = VIEW_CLASSES["speaking"](app)
    view.prepare()
    view.mode = "talk"
    view.render()
    card = view._feedback_card(SPEAKING_FB, read_mode=False)
    assert card is not None
    view._feedback_card(SPEAKING_FB, read_mode=True)
    view.recording = True
    view.render()


def test_writing_feedback(app):
    view = VIEW_CLASSES["writing"](app)
    view.prepare()
    view.feedback = WRITING_FB
    view.render()
    assert len(view.root.controls) > 3


def test_vocabulary_review(app):
    view = VIEW_CLASSES["vocabulary"](app)
    view.prepare()
    view._start_review()
    view._reveal()
    view._answer(True)
    assert view.known == 1


def test_levels_names_cover_all_skills():
    for s in lv.SKILLS:
        assert s in lv.SKILL_NAMES
