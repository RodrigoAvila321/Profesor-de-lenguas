"""The AI tutor. Claude is the default text engine (corrections, explanations, levelling).

The rest of the app only talks to `Tutor`, so a different provider can be
plugged in later by implementing `LLMProvider.generate_json`.
"""

from __future__ import annotations

import json
from typing import Protocol

from ..config import Settings
from . import schemas

TUTOR_SYSTEM = """You are a warm, encouraging and precise English teacher for native Spanish speakers.
Rules:
- Write learner-facing explanations in clear English adapted to the learner's CEFR level.
- Every field ending in `_es` must contain a faithful, natural Latin American Spanish translation of its English twin.
- Be specific: quote the learner's exact words when correcting them, and explain the rule briefly.
- Never invent errors. If something is correct, say so.
- Keep a positive tone: celebrate what is good before what needs work."""


class TutorError(Exception):
    """A user-presentable error (shown in the UI)."""


class LLMProvider(Protocol):
    def generate_json(self, system: str, prompt: str, schema: dict, effort: str = "medium", max_tokens: int = 16000) -> dict: ...


class ClaudeProvider:
    """Claude via the official Anthropic SDK, with structured outputs."""

    # Models that support server-side refusal fallbacks (not Haiku 5.5).
    _FALLBACK_MODELS = {"claude-opus-5-5", "claude-sonnet-5-5"}

    def __init__(self, api_key: str, model: str):
        import anthropic  # imported lazily so the app starts fast and works offline

        self._anthropic = anthropic
        self.client = anthropic.Anthropic(api_key=api_key, max_retries=3, timeout=180.0)
        self.model = model

    def generate_json(self, system: str, prompt: str, schema: dict, effort: str = "medium", max_tokens: int = 16000) -> dict:
        anthropic = self._anthropic
        kwargs = dict(
            model=self.model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": prompt}],
            output_config={"effort": effort, "format": {"type": "json_schema", "schema": schema}},
        )
        try:
            if self.model in self._FALLBACK_MODELS:
                response = self.client.beta.messages.create(
                    betas=["server-side-fallback-2026-07-01"], fallbacks="default", **kwargs
                )
            else:
                response = self.client.messages.create(**kwargs)
        except anthropic.AuthenticationError as e:
            raise TutorError("Your Anthropic API key is not valid. Check it in Settings.") from e
        except anthropic.PermissionDeniedError as e:
            raise TutorError("Your Anthropic API key does not have access to this model.") from e
        except anthropic.NotFoundError as e:
            raise TutorError(f"Model '{self.model}' was not found. Choose another model in Settings.") from e
        except anthropic.RateLimitError as e:
            raise TutorError("Too many requests right now. Wait a minute and try again.") from e
        except anthropic.BadRequestError as e:
            raise TutorError(f"The AI service rejected the request: {e.message}") from e
        except anthropic.APIStatusError as e:
            raise TutorError(f"The AI service had a problem ({e.status_code}). Try again later.") from e
        except anthropic.APIConnectionError as e:
            raise TutorError("No connection to the AI service. Check your internet.") from e

        if response.stop_reason == "refusal":
            raise TutorError("The AI declined this request. Try different content.")
        if response.stop_reason == "max_tokens":
            raise TutorError("The answer was too long and got cut. Try a shorter text.")
        text = next((b.text for b in response.content if b.type == "text"), None)
        if not text:
            raise TutorError("The AI returned an empty answer. Try again.")
        try:
            return json.loads(text)
        except json.JSONDecodeError as e:
            raise TutorError("The AI answer could not be read. Try again.") from e


def _clip(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[:limit] + " [...]"


class Tutor:
    def __init__(self, settings: Settings, provider: LLMProvider | None = None):
        self.settings = settings
        self._provider = provider

    @property
    def available(self) -> bool:
        return self._provider is not None or self.settings.has_ai

    @property
    def provider(self) -> LLMProvider:
        if self._provider is None:
            if not self.settings.has_ai:
                raise TutorError("Add your Anthropic API key in Settings to use the AI tutor.")
            self._provider = ClaudeProvider(self.settings.anthropic_api_key.strip(), self.settings.claude_model)
        return self._provider

    def _ask(self, prompt: str, schema: dict, effort: str = "medium", max_tokens: int = 16000) -> dict:
        return self.provider.generate_json(TUTOR_SYSTEM, prompt, schema, effort=effort, max_tokens=max_tokens)

    # -- writing -----------------------------------------------------------
    def evaluate_writing(self, task: str, text: str, level: str) -> dict:
        prompt = f"""The learner's current level is {level}.
Writing task: {task}

Learner's text:
<text>
{_clip(text, 8000)}
</text>

Evaluate the text:
- estimated_level: the CEFR level this text shows.
- score: 0-100 for how well it completes the task at the learner's level.
- corrected_text: the full text with errors fixed, keeping the learner's voice and ideas.
- errors: every real error, quoting the exact original fragment.
- vocabulary_upgrades: 3-6 places where a richer word, collocation or phrasal verb (one step above {level}) would sound better; give 2-3 options each and an example.
- strengths: 2-3 short points. next_steps: 2-3 concrete tips (with Spanish twins in next_steps_es)."""
        return self._ask(prompt, schemas.WRITING_FEEDBACK)

    # -- speaking ----------------------------------------------------------
    def evaluate_speaking(self, level: str, transcript: str, mode: str, expected: str = "", question: str = "", missed_words: list[str] | None = None) -> dict:
        if mode == "read_aloud":
            context = f"""The learner read this sentence aloud:
<expected>{expected}</expected>
Speech recognition heard:
<heard>{transcript}</heard>
Words that were not recognised as expected (likely pronunciation problems): {", ".join(missed_words or []) or "none"}.
Focus on pronunciation: for each problem word give a practical tip (stress, vowel sound, silent letters, similar Spanish sound)."""
        else:
            context = f"""The learner answered this question out loud:
<question>{question}</question>
Speech recognition transcript of the answer:
<heard>{transcript}</heard>
Focus on grammar, vocabulary and fluency. Ignore missing punctuation and capitalisation (it is a transcript).
If a word looks like a recognition error caused by pronunciation, add it to pronunciation_tips."""
        prompt = f"""The learner's current speaking level is {level}.
{context}
- corrected_version: what they said, corrected.
- natural_alternative: how a native speaker would naturally say it at about {level} level.
- follow_up_question: a short question to keep the conversation going."""
        return self._ask(prompt, schemas.SPEAKING_FEEDBACK)

    def speaking_task(self, level: str, topic_hint: str = "") -> dict:
        prompt = f"""Create a speaking practice task for a {level} learner{(' about ' + topic_hint) if topic_hint else ''}.
- sentences: 3 sentences to read aloud, natural and useful, suitable for {level}, each 6-20 words.
- question: one open conversation question suitable for {level}."""
        return self._ask(prompt, schemas.SPEAKING_TASK, effort="low", max_tokens=4000)

    # -- listening ---------------------------------------------------------
    def listening_script(self, level: str, headline: str, summary: str, source: str) -> dict:
        words = {"A1": "60-90", "A2": "90-130", "B1": "130-180", "B2": "180-240", "C1": "240-300", "C2": "280-340"}[level]
        prompt = f"""Write a short radio news script for a {level} English learner, based on this real news item from {source}.
Headline: {headline}
Summary: {_clip(summary, 2000)}

- script: {words} words, written to be read aloud by a news presenter, vocabulary and grammar suitable for {level}. Only use facts given above; do not invent details, numbers or quotes.
- translation_es: Spanish translation of the script.
- questions: 3 multiple-choice comprehension questions (4 options each) answerable from the script."""
        return self._ask(prompt, schemas.LISTENING_SCRIPT, effort="low")

    def explain_listening(self, level: str, script: str, understood: str) -> dict:
        prompt = f"""A {level} learner listened to this audio and said they understood it: "{understood}".
Transcript:
<transcript>
{_clip(script, 6000)}
</transcript>
Help them understand what it meant:
- simple_explanation: what the audio says, in very simple English.
- key_phrases: the 4-8 expressions most likely to be hard for a {level} learner.
- sentences: each sentence of the transcript with a simpler paraphrase and a Spanish translation."""
        return self._ask(prompt, schemas.LISTENING_EXPLANATION)

    # -- reading -----------------------------------------------------------
    def reading_support(self, level: str, title: str, text: str) -> dict:
        prompt = f"""A {level} learner is reading this article.
Title: {title}
<article>
{_clip(text, 12000)}
</article>
- estimated_level: CEFR level of the article.
- summary: 2-3 sentence summary in simple English.
- glossary: the 6-10 words or expressions most useful and difficult for a {level} learner, with a simple definition, Spanish translation and an example sentence.
- questions: 3 multiple-choice comprehension questions (4 options each)."""
        return self._ask(prompt, schemas.READING_SUPPORT, effort="low")

    def adapt_text(self, level: str, title: str, text: str) -> dict:
        prompt = f"""Rewrite this news article for a {level} English learner.
Keep every fact accurate; do not add information. Use vocabulary and grammar suitable for {level}.
Keep it to about 120-350 words depending on the level, in short paragraphs.
Title: {title}
<article>
{_clip(text, 12000)}
</article>"""
        return self._ask(prompt, schemas.ADAPTED_TEXT, effort="low")

    def translate(self, paragraphs: list[str]) -> list[str]:
        payload = json.dumps(paragraphs, ensure_ascii=False)
        prompt = f"""Translate each English paragraph in this JSON list into natural Latin American Spanish.
Return exactly {len(paragraphs)} translations in the same order.
{_clip(payload, 15000)}"""
        result = self._ask(prompt, schemas.TRANSLATION, effort="low")
        out = list(result.get("translations", []))
        return (out + [""] * len(paragraphs))[: len(paragraphs)]

    # -- placement ---------------------------------------------------------
    def placement_writing(self, text: str, estimated_level: str) -> dict:
        return self.evaluate_writing(
            "Placement test: write 4-8 sentences about yourself, your work or studies, and your plans for the future.",
            text,
            estimated_level,
        )

    def study_plan(self, levels: dict[str, str], weak_points: list[str]) -> dict:
        prompt = f"""A Spanish-speaking learner just finished a placement test.
Levels per skill: {json.dumps(levels)}.
Observed weak points: {"; ".join(weak_points) or "none recorded"}.
Create a personalised plan:
- summary: 2-3 encouraging sentences about where they are and what to focus on.
- focus_areas: 3 areas with a concrete goal each.
- weekly_plan: 7 entries (Monday to Sunday), 15-30 minutes each, mixing reading, listening, speaking, writing and vocabulary, with more time on weaker skills."""
        return self._ask(prompt, schemas.STUDY_PLAN, effort="medium")
