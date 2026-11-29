import json
import random
from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from profesor import content
from profesor import levels as lv
from profesor.config import Settings, SettingsStore
from profesor.db import Database
from profesor.services import ai, news, schemas, speech


# --------------------------------------------------------------------- levels
def run_test(answer_fn, seed=1):
    qs = content.placement_questions(random.Random(seed))
    eng = lv.PlacementEngine(qs, rng=random.Random(seed))
    n = 0
    while (q := eng.next_question()) is not None:
        eng.answer(q, answer_fn(q))
        n += 1
        assert n <= eng.max_questions
    return eng


def test_placement_all_correct_reaches_c2():
    eng = run_test(lambda q: q["answer"])
    assert eng.finished
    assert eng.overall_level() == "C2"


def test_placement_all_wrong_is_a1():
    eng = run_test(lambda q: (q["answer"] + 1) % 4)
    assert eng.overall_level() == "A1"


def test_placement_knows_up_to_b1():
    eng = run_test(lambda q: q["answer"] if lv.level_index(q["level"]) <= 2 else (q["answer"] + 1) % 4)
    assert eng.overall_level() == "B1"
    assert set(eng.skill_levels()) == set(lv.QUESTION_SKILLS)


def test_skipped_question_counts_as_wrong():
    qs = content.placement_questions(random.Random(3))
    eng = lv.PlacementEngine(qs, rng=random.Random(3))
    q = eng.next_question()
    assert eng.answer(q, None) is False


def test_blocks_mix_skills():
    qs = content.placement_questions(random.Random(5))
    eng = lv.PlacementEngine(qs, rng=random.Random(5))
    first_block = []
    for _ in range(lv.BLOCK_SIZE):
        q = eng.next_question()
        first_block.append(q["skill"])
        eng.answer(q, q["answer"])
    assert len(set(first_block)) >= 3


def test_apply_points_level_up_and_down():
    assert lv.apply_points("A2", 95, 10) == ("B1", lv.POINTS_AFTER_LEVEL_UP, 1)
    assert lv.apply_points("B1", 5, -10) == ("A2", lv.POINTS_AFTER_LEVEL_DOWN, -1)
    assert lv.apply_points("A1", 5, -10) == ("A1", 0, 0)
    assert lv.apply_points("C2", 99, 10)[0] == "C2"


def test_combine_placement():
    out = lv.combine_placement({"grammar": "B1", "vocabulary": "B2", "reading": "B2", "listening": "B1"}, writing_level="B1")
    assert out == {"reading": "B2", "listening": "B1", "writing": "B1", "speaking": "A2"}


def test_estimate_text_level_orders_texts():
    easy = "I like cats. The cat is big. It is red."
    hard = ("Notwithstanding considerable institutional resistance, the commission's comprehensive "
            "recommendations fundamentally transformed governmental accountability mechanisms internationally.")
    assert lv.level_index(lv.estimate_text_level(easy)) < lv.level_index(lv.estimate_text_level(hard))


# -------------------------------------------------------------------- content
def test_placement_bank_is_valid():
    raw = json.loads((content._DIR / "placement.json").read_text(encoding="utf-8"))
    ids = [q["id"] for q in raw]
    assert len(ids) == len(set(ids))
    for level in lv.LEVELS:
        pool = [q for q in raw if q["level"] == level]
        assert len(pool) >= lv.BLOCK_SIZE
        assert {q["skill"] for q in pool} == set(lv.QUESTION_SKILLS)
    for q in raw:
        assert 0 <= q["answer"] < len(q["options"])
        assert q["prompt_es"]


def test_shuffle_keeps_correct_answer():
    raw = {q["id"]: q for q in json.loads((content._DIR / "placement.json").read_text(encoding="utf-8"))}
    for q in content.placement_questions(random.Random(9)):
        assert q["options"][q["answer"]] == raw[q["id"]]["options"][raw[q["id"]]["answer"]]


def test_library_items_are_consistent():
    for item in content.library():
        assert len(item["paragraphs"]) == len(item["translation_es"])
        for q in item["questions"]:
            assert 0 <= q["answer_index"] < len(q["options"])
    assert content.library("B2")[0]["level"] == "B2"


def test_prompts_cover_all_levels():
    for level in lv.LEVELS:
        sp = content.speaking_prompts(level)
        assert sp["sentences"] and sp["questions"]
        assert content.writing_prompts(level)


# ------------------------------------------------------------------------- db
@pytest.fixture
def db(tmp_path):
    return Database(tmp_path / "t.db")


def test_db_levels_and_activity(db):
    db.set_levels({"reading": "B1", "listening": "A2", "speaking": "A2", "writing": "B1"})
    assert db.level_of("reading") == "B1"
    info = db.record_activity("reading", "news", "Some article", 90)
    assert info["change"] == 1 and info["level"] == "B2"
    assert db.activity_counts()["reading"] == 1
    assert db.recent_activities()[0]["title"] == "Some article"
    assert db.streak() == 1


def test_db_streak_counts_consecutive_days(db, monkeypatch):
    db.record_activity("writing", "essay", "x", 5)
    assert db.streak(date.today() + timedelta(days=1)) == 1
    assert db.streak(date.today() + timedelta(days=2)) == 0


def test_db_vocab_leitner(db):
    assert db.add_word("burnout", "agotamiento")
    assert not db.add_word("Burnout")  # case-insensitive unique
    w = db.due_words()[0]
    db.review_word(w["id"], True)
    assert db.due_words() == []
    db.review_word(w["id"], False)
    assert db.words()[0]["box"] == 1


def test_profile_kv(db):
    db.set("placement_done", True)
    assert db.placement_done


def test_settings_roundtrip(tmp_path):
    store = SettingsStore(tmp_path / "s.json")
    s = store.load()
    assert not s.has_ai
    s.anthropic_api_key = "sk-test"
    store.save(s)
    s2 = store.load()
    assert s2.has_ai and s2.claude_model == "claude-opus-5-5"


def test_settings_ignores_unknown_keys(tmp_path):
    p = tmp_path / "s.json"
    p.write_text(json.dumps({"voice": "en-GB-RyanNeural", "bogus": 1}))
    assert SettingsStore(p).load().voice == "en-GB-RyanNeural"


# --------------------------------------------------------------------- speech
def test_compare_reading_detects_missed_words():
    r = speech.compare_reading("I have two brothers and one sister.", "I have to brothers and one sister")
    assert r["missed"] == ["two"]
    assert 0.8 < r["accuracy"] < 1


def test_compare_reading_numbers_and_case():
    r = speech.compare_reading("I am 25 years old", "i am twenty five years old")
    assert "25" in r["missed"]  # spoken as two words
    r2 = speech.compare_reading("Today is Monday.", "today is monday")
    assert r2["accuracy"] == 1.0


def test_transcribe_requires_recording(tmp_path):
    with pytest.raises(speech.SpeechError):
        speech.transcribe(Settings(), str(tmp_path / "missing.wav"))


def test_transcribe_requires_key(tmp_path):
    f = tmp_path / "a.wav"
    f.write_bytes(b"0" * 5000)
    with pytest.raises(speech.SpeechError, match="OpenAI"):
        speech.transcribe(Settings(stt_provider="openai"), str(f))


# ----------------------------------------------------------------------- news
RSS = b"""<?xml version="1.0"?><rss version="2.0"><channel><title>T</title>
<item><title>Big &amp; news</title><link>https://example.com/a</link>
<description>&lt;p&gt;Summary here.&lt;/p&gt;</description><pubDate>Mon, 02 Nov 2026 10:00:00 GMT</pubDate></item>
<item><title>Radio</title><link>https://example.com/r</link><enclosure url="https://example.com/r.mp3" type="audio/mpeg" length="1"/></item>
</channel></rss>"""


def test_parse_feed():
    items = news.parse_feed("x", "X", RSS)
    assert items[0].title == "Big & news"
    assert items[0].summary == "Summary here."
    assert items[0].published == "2026-11-02"
    assert items[1].audio_url.endswith(".mp3")


def test_extract_paragraphs_skips_boilerplate():
    page = """<html><body><nav><p>Menu menu menu menu menu menu menu menu menu menu menu menu</p></nav>
    <article><p>The first real paragraph of the article is long enough to be kept by the extractor.</p>
    <p>Subscribe to our newsletter to get more stories like this one every single day.</p>
    <p>A second real paragraph explains the details of the story with plenty of words.</p></article>
    <footer><p>Copyright 2026 all rights reserved by the publisher of this site.</p></footer></body></html>"""
    paras = news.extract_paragraphs(page)
    assert len(paras) == 2
    assert paras[0].startswith("The first real paragraph")


def test_fetch_headlines_tolerates_failures(monkeypatch):
    def fake_get(url, timeout=15.0):
        if "bbc" in url:
            raise news.NewsError("down")
        return RSS

    monkeypatch.setattr(news, "_http_get", fake_get)
    items, errors = news.fetch_headlines(["bbc_world", "npr_business"])
    assert errors == ["BBC News - World"]
    assert items and items[0].source == "NPR - Business"


# ------------------------------------------------------------------------- ai
class FakeProvider:
    def __init__(self, reply):
        self.reply = reply
        self.calls = []

    def generate_json(self, system, prompt, schema, effort="medium", max_tokens=16000):
        self.calls.append((prompt, schema, effort))
        return self.reply


def test_tutor_unavailable_without_key():
    t = ai.Tutor(Settings())
    assert not t.available
    with pytest.raises(ai.TutorError):
        t.evaluate_writing("task", "text", "B1")


def test_tutor_translate_pads_and_trims():
    t = ai.Tutor(Settings(), provider=FakeProvider({"translations": ["uno"]}))
    assert t.translate(["one", "two"]) == ["uno", ""]


def test_tutor_uses_writing_schema():
    fp = FakeProvider({"estimated_level": "B1"})
    t = ai.Tutor(Settings(), provider=fp)
    t.evaluate_writing("Describe your day", "I goes to work.", "A2")
    prompt, schema, effort = fp.calls[0]
    assert schema is schemas.WRITING_FEEDBACK
    assert "I goes to work." in prompt


def _check_schema(node, path="root"):
    if isinstance(node, dict):
        if node.get("type") == "object":
            assert node.get("additionalProperties") is False, path
            assert set(node["required"]) == set(node["properties"]), path
        for k, v in node.items():
            _check_schema(v, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            _check_schema(v, f"{path}[{i}]")


@pytest.mark.parametrize("name", [n for n in dir(schemas) if n.isupper() and isinstance(getattr(schemas, n), dict) and getattr(schemas, n).get("type") == "object"])
def test_schemas_are_strict(name):
    _check_schema(getattr(schemas, name), name)


class _FakeMessages:
    def __init__(self, response):
        self.response = response
        self.kwargs = None

    def create(self, **kwargs):
        self.kwargs = kwargs
        return self.response


def _provider_with(response, model="claude-opus-5-5"):
    p = ai.ClaudeProvider("sk-test", model)
    beta = _FakeMessages(response)
    plain = _FakeMessages(response)
    p.client = SimpleNamespace(beta=SimpleNamespace(messages=beta), messages=plain)
    return p, beta, plain


def _resp(text, stop="end_turn"):
    return SimpleNamespace(stop_reason=stop, content=[SimpleNamespace(type="text", text=text)])


def test_claude_provider_parses_json_and_uses_fallbacks():
    p, beta, plain = _provider_with(_resp('{"translations": ["hola"]}'))
    out = p.generate_json("sys", "hi", schemas.TRANSLATION, effort="low")
    assert out == {"translations": ["hola"]}
    assert beta.kwargs["fallbacks"] == "default"
    assert beta.kwargs["output_config"]["format"]["schema"] is schemas.TRANSLATION
    assert beta.kwargs["output_config"]["effort"] == "low"
    assert plain.kwargs is None


def test_claude_provider_haiku_has_no_fallbacks():
    p, beta, plain = _provider_with(_resp("{}"), model="claude-haiku-5-5")
    p.generate_json("sys", "hi", schemas.TRANSLATION)
    assert beta.kwargs is None and "fallbacks" not in plain.kwargs


@pytest.mark.parametrize("stop", ["refusal", "max_tokens"])
def test_claude_provider_stop_reasons(stop):
    p, *_ = _provider_with(_resp("{}", stop=stop))
    with pytest.raises(ai.TutorError):
        p.generate_json("sys", "hi", schemas.TRANSLATION)


# ------------------------------------------------------------ professional
def test_profile_text_uses_role_industry_and_topics():
    s = Settings(job_title="Maintenance Manager", industry="Mining", focus_topics=["finance", "operations"])
    text = s.profile_text
    assert "Maintenance Manager" in text and "Mining" in text
    assert "KPIs, finance & reporting" in text and "Meetings" not in text


def test_profile_text_defaults_to_all_topics():
    assert "Emails & negotiation" in Settings().profile_text


def test_tutor_prompts_include_profile():
    fp = FakeProvider({"lines": []})
    t = ai.Tutor(Settings(job_title="CFO", industry="Energy"), provider=fp)
    t.meeting_dialogue("B2", "Emails & negotiation")
    prompt, schema, _ = fp.calls[0]
    assert schema is schemas.MEETING_DIALOGUE
    assert "CFO" in prompt and "Energy" in prompt and "B2" in prompt
    assert "executive English coach" in ai.TUTOR_SYSTEM


def test_dialogue_voices_are_distinct():
    a, b = speech.dialogue_voices(Settings(voice="en-GB-RyanNeural", second_voice="en-GB-RyanNeural"))
    assert a != b
    a, b = speech.dialogue_voices(Settings(tts_provider="openai", openai_api_key="k", openai_tts_voice="onyx"))
    assert a == "onyx" and b != "onyx"


def test_synthesize_dialogue_alternates_voices(monkeypatch):
    import asyncio

    used = []

    async def fake(settings, text, slow=False, voice=None):
        used.append(voice)
        return text.encode()

    monkeypatch.setattr(speech, "synthesize", fake)
    out = asyncio.run(speech.synthesize_dialogue(Settings(), [("A", "Hello."), ("B", "Hi."), ("A", "Let's start.")]))
    assert out == b"Hello.Hi.Let's start."
    assert used[0] == used[2] != used[1]


def test_library_and_placement_are_business_themed():
    from profesor.config import TOPICS

    assert all(item.get("topic") in TOPICS for item in content.library())
    assert {item["topic"] for item in content.library()} == set(TOPICS)


def test_dialogue_voices_match_gender():
    a, b = speech.dialogue_voices(Settings(), ("male", "female"))
    assert a in speech.EDGE_VOICES["male"] and b in speech.EDGE_VOICES["female"]
    a, b = speech.dialogue_voices(Settings(), ("female", "female"))
    assert a != b and {a, b} <= set(speech.EDGE_VOICES["female"])
    a, b = speech.dialogue_voices(Settings(tts_provider="openai", openai_api_key="k"), ("male", "male"))
    assert a != b and {a, b} <= set(speech.OPENAI_VOICES["male"])


def test_main_uses_system_certificates_on_macos(monkeypatch):
    import importlib.util
    import pathlib
    import sys as _sys
    import truststore

    spec = importlib.util.spec_from_file_location("app_main", pathlib.Path(__file__).parents[1] / "src" / "main.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)  # on Linux: no injection at import time
    calls = []
    monkeypatch.setattr(truststore, "inject_into_ssl", lambda: calls.append(1))
    monkeypatch.setattr(_sys, "platform", "darwin")
    assert mod.use_system_certificates() is True and calls == [1]
    monkeypatch.setattr(_sys, "platform", "linux")
    assert mod.use_system_certificates() is False


# --------------------------------------------------------------- free tools
from profesor.services import free_tools  # noqa: E402

ARTICLE = [
    "Several of the world's largest copper producers have raised their output targets for next year, betting that investment in electricity grids will keep demand strong.",
    "The companies said higher energy and labour costs had squeezed margins in the third quarter, but productivity programmes would help offset the pressure.",
    "Analysts warned that new projects in Chile remain exposed to permitting delays and water constraints.",
]


@pytest.fixture
def free_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(free_tools, "data_dir", lambda: tmp_path)
    monkeypatch.setattr(free_tools, "_translations", free_tools._JsonCache("t"))
    monkeypatch.setattr(free_tools, "_definitions", free_tools._JsonCache("d"))
    return tmp_path


def test_split_for_translation_respects_byte_limit():
    text = " ".join(ARTICLE * 6) + " " + "x" * 30 + " ñandú" * 200
    chunks = free_tools.split_for_translation(text)
    assert all(len(c.encode("utf-8")) <= free_tools.MAX_QUERY_BYTES for c in chunks)
    assert " ".join(chunks).split() == text.split()


def test_translate_uses_mymemory_and_cache(free_cache, monkeypatch):
    calls = []

    def fake(url, params=None, timeout=15.0):
        calls.append(params)
        return {"responseStatus": 200, "responseData": {"translatedText": "hola &amp; adiós"}}

    monkeypatch.setattr(free_tools, "_http_get_json", fake)
    assert free_tools.translate_text("hello and goodbye", email="me@example.com") == "hola & adiós"
    assert calls[0]["langpair"] == "en|es" and calls[0]["de"] == "me@example.com"
    free_tools.translate_text("hello and goodbye")
    assert len(calls) == 1  # second time comes from the cache


def test_translate_reports_daily_limit(free_cache, monkeypatch):
    monkeypatch.setattr(
        free_tools, "_http_get_json",
        lambda url, params=None, timeout=15.0: {"responseStatus": 429, "responseData": {"translatedText": "MYMEMORY WARNING: YOU USED ALL AVAILABLE FREE TRANSLATIONS FOR TODAY"}},
    )
    with pytest.raises(free_tools.FreeToolsError, match="daily limit"):
        free_tools.translate_text("hello")


def test_define_word_parses_and_tries_base_forms(free_cache, monkeypatch):
    seen = []

    def fake(url, params=None, timeout=15.0):
        seen.append(url.rsplit("/", 1)[-1])
        if url.endswith("/squeeze"):
            return [{"word": "squeeze", "phonetic": "/skwiːz/", "meanings": [{"partOfSpeech": "verb", "definitions": [
                {"definition": "Press firmly."}, {"definition": "Reduce profits.", "example": "Costs squeezed our margins."}]}]}]
        return None  # 404

    monkeypatch.setattr(free_tools, "_http_get_json", fake)
    d = free_tools.define_word("squeezed")
    assert d["definition"] == "Reduce profits." and d["part_of_speech"] == "verb" and d["phonetic"] == "/skwiːz/"
    assert "squeeze" in seen
    assert free_tools.define_word("qwertyuiop") is None


def test_glossary_skips_common_words_and_names():
    words = free_tools.extract_glossary_words(ARTICLE, "B2")
    assert "constraints" in words and "margins" in words
    assert "chile" not in words and "the" not in words and "companies" not in words
    assert len(free_tools.extract_glossary_words(ARTICLE, "A2")) >= len(free_tools.extract_glossary_words(ARTICLE, "C2"))


def test_gap_fill_questions_are_valid():
    words = free_tools.extract_glossary_words(ARTICLE, "B2")
    qs = free_tools.make_gap_fill(ARTICLE, words, n=5)
    assert qs
    used = set()
    for q in qs:
        assert "_____" in q["question"]
        assert 3 <= len(q["options"]) <= 4
        answer = q["options"][q["answer_index"]]
        assert answer.lower() in [w.lower() for w in words]
        used.add(q["question"])
    assert len(used) == len(qs)  # each question uses a different sentence
