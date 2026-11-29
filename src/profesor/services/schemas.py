"""JSON schemas for the tutor's structured outputs.

Every learner-facing English text has a Spanish twin (`*_es`) so the UI can
show English first and reveal the translation with the "Ver traducción" button
without an extra API call.
"""

from __future__ import annotations

LEVEL_ENUM = {"type": "string", "enum": ["A1", "A2", "B1", "B2", "C1", "C2"]}


def obj(props: dict) -> dict:
    return {
        "type": "object",
        "properties": props,
        "required": list(props.keys()),
        "additionalProperties": False,
    }


def arr(items: dict) -> dict:
    return {"type": "array", "items": items}


STR = {"type": "string"}
INT = {"type": "integer"}

QUIZ_QUESTION = obj(
    {
        "question": STR,
        "options": arr(STR),
        "answer_index": INT,
        "explanation": STR,
        "explanation_es": STR,
    }
)

GLOSSARY_ITEM = obj(
    {
        "word": STR,
        "definition": STR,
        "translation_es": STR,
        "example": STR,
    }
)

WRITING_FEEDBACK = obj(
    {
        "estimated_level": LEVEL_ENUM,
        "score": INT,
        "overall_comment": STR,
        "overall_comment_es": STR,
        "corrected_text": STR,
        "errors": arr(
            obj(
                {
                    "original": STR,
                    "correction": STR,
                    "type": {
                        "type": "string",
                        "enum": ["grammar", "spelling", "vocabulary", "punctuation", "word_order", "style", "tone"],
                    },
                    "explanation": STR,
                    "explanation_es": STR,
                }
            )
        ),
        "vocabulary_upgrades": arr(
            obj(
                {
                    "instead_of": STR,
                    "try": arr(STR),
                    "example": STR,
                    "note_es": STR,
                }
            )
        ),
        "register_feedback": STR,
        "register_feedback_es": STR,
        "strengths": arr(STR),
        "next_steps": arr(STR),
        "next_steps_es": arr(STR),
    }
)

SPEAKING_FEEDBACK = obj(
    {
        "estimated_level": LEVEL_ENUM,
        "score": INT,
        "feedback": STR,
        "feedback_es": STR,
        "corrected_version": STR,
        "grammar_issues": arr(
            obj(
                {
                    "original": STR,
                    "correction": STR,
                    "explanation": STR,
                    "explanation_es": STR,
                }
            )
        ),
        "pronunciation_tips": arr(
            obj(
                {
                    "word": STR,
                    "tip": STR,
                    "tip_es": STR,
                }
            )
        ),
        "natural_alternative": STR,
        "register_feedback": STR,
        "register_feedback_es": STR,
        "follow_up_question": STR,
        "follow_up_question_es": STR,
    }
)

LISTENING_SCRIPT = obj(
    {
        "title": STR,
        "script": STR,
        "translation_es": STR,
        "questions": arr(QUIZ_QUESTION),
    }
)

LISTENING_EXPLANATION = obj(
    {
        "simple_explanation": STR,
        "simple_explanation_es": STR,
        "key_phrases": arr(
            obj(
                {
                    "phrase": STR,
                    "meaning": STR,
                    "meaning_es": STR,
                }
            )
        ),
        "sentences": arr(
            obj(
                {
                    "sentence": STR,
                    "paraphrase": STR,
                    "translation_es": STR,
                }
            )
        ),
    }
)

READING_SUPPORT = obj(
    {
        "estimated_level": LEVEL_ENUM,
        "summary": STR,
        "summary_es": STR,
        "glossary": arr(GLOSSARY_ITEM),
        "questions": arr(QUIZ_QUESTION),
    }
)

ADAPTED_TEXT = obj(
    {
        "title": STR,
        "paragraphs": arr(STR),
    }
)

TRANSLATION = obj({"translations": arr(STR)})

STUDY_PLAN = obj(
    {
        "summary": STR,
        "summary_es": STR,
        "focus_areas": arr(
            obj(
                {
                    "skill": {"type": "string", "enum": ["reading", "listening", "speaking", "writing", "grammar", "vocabulary"]},
                    "goal": STR,
                    "goal_es": STR,
                }
            )
        ),
        "weekly_plan": arr(
            obj(
                {
                    "day": STR,
                    "skill": {"type": "string", "enum": ["reading", "listening", "speaking", "writing", "vocabulary"]},
                    "activity": STR,
                    "activity_es": STR,
                    "minutes": INT,
                }
            )
        ),
    }
)

SPEAKING_TASK = obj(
    {
        "sentences": arr(STR),
        "question": STR,
        "question_es": STR,
    }
)

SPEAKER = {"type": "string", "enum": ["A", "B"]}

MEETING_DIALOGUE = obj(
    {
        "title": STR,
        "context": STR,
        "context_es": STR,
        "speakers": arr(obj({"id": SPEAKER, "name": STR, "role": STR, "gender": {"type": "string", "enum": ["female", "male"]}})),
        "lines": arr(obj({"speaker": SPEAKER, "text": STR, "translation_es": STR})),
        "key_phrases": arr(obj({"phrase": STR, "meaning": STR, "meaning_es": STR})),
        "questions": arr(QUIZ_QUESTION),
    }
)
