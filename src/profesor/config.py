"""App paths and user settings (API keys, providers, preferences).

Settings are stored as a JSON file in the app's private data directory.
On packaged apps Flet sets FLET_APP_STORAGE_DATA / FLET_APP_STORAGE_TEMP;
when running from source we fall back to ~/.profesor-de-lenguas.
"""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

CLAUDE_MODELS = {
    "claude-opus-5-5": "Claude Opus 5.5 (best quality)",
    "claude-sonnet-5-5": "Claude Sonnet 5.5 (balanced)",
    "claude-haiku-5-5": "Claude Haiku 5.5 (cheapest)",
}
DEFAULT_CLAUDE_MODEL = "claude-opus-5-5"

STT_PROVIDERS = {
    "openai": "OpenAI (cloud, needs OpenAI key)",
    "local": "Whisper local (Windows/desktop only, free)",
    "none": "Disabled",
}
TTS_PROVIDERS = {
    "edge": "Microsoft Edge neural voices (free, no key)",
    "openai": "OpenAI TTS (needs OpenAI key)",
}
# Business topics the learner can prioritise (used to tailor AI content).
TOPICS = {
    "meetings": ("Meetings & presentations", "Reuniones y presentaciones"),
    "negotiation": ("Emails & negotiation", "Correos y negociación"),
    "finance": ("KPIs, finance & reporting", "KPIs, finanzas y reportes"),
    "operations": ("Operations & industry", "Operaciones e industria"),
}

VOICES = {
    "en-US-AriaNeural": "US - Aria (female)",
    "en-US-GuyNeural": "US - Guy (male)",
    "en-GB-SoniaNeural": "UK - Sonia (female)",
    "en-GB-RyanNeural": "UK - Ryan (male)",
    "en-AU-NatashaNeural": "Australia - Natasha (female)",
}


def data_dir() -> Path:
    base = os.environ.get("FLET_APP_STORAGE_DATA")
    path = Path(base) if base else Path.home() / ".profesor-de-lenguas"
    path.mkdir(parents=True, exist_ok=True)
    return path


def cache_dir() -> Path:
    base = os.environ.get("FLET_APP_STORAGE_TEMP")
    path = Path(base) / "profesor-cache" if base else data_dir() / "cache"
    path.mkdir(parents=True, exist_ok=True)
    return path


@dataclass
class Settings:
    anthropic_api_key: str = ""
    claude_model: str = DEFAULT_CLAUDE_MODEL
    openai_api_key: str = ""
    stt_provider: str = "openai"
    openai_stt_model: str = "gpt-4o-transcribe"
    local_whisper_model: str = "base.en"
    tts_provider: str = "edge"
    voice: str = "en-US-AriaNeural"
    openai_tts_voice: str = "alloy"
    theme_mode: str = "light"  # system | light | dark
    enabled_sources: list[str] = field(default_factory=list)  # empty = all
    # Professional profile (tailors AI content to the learner's job)
    job_title: str = ""
    industry: str = ""
    focus_topics: list[str] = field(default_factory=lambda: list(TOPICS))
    second_voice: str = "en-GB-RyanNeural"
    # Free translation (MyMemory): an optional email raises the daily limit (~5k -> ~50k chars).
    mymemory_email: str = ""
    # Course being studied: "en" (Business English) or "zh" (Mandarin Chinese from zero).
    language: str = "en"
    zh_voice: str = "zh-CN-XiaoxiaoNeural"

    @property
    def profile_text(self) -> str:
        """One-line description of the learner for AI prompts."""
        parts = []
        if self.job_title.strip():
            parts.append(f"works as {self.job_title.strip()}")
        if self.industry.strip():
            parts.append(f"in the {self.industry.strip()} sector")
        who = "The learner is a Spanish-speaking manager" + (" who " + " ".join(parts) if parts else "")
        topics = [TOPICS[t][0] for t in self.focus_topics if t in TOPICS] or [v[0] for v in TOPICS.values()]
        return f"{who}. Priority business topics: {', '.join(topics)}."

    @property
    def has_ai(self) -> bool:
        return bool(self.anthropic_api_key.strip())

    @property
    def has_openai(self) -> bool:
        return bool(self.openai_api_key.strip())

    @property
    def has_stt(self) -> bool:
        if self.stt_provider == "openai":
            return self.has_openai
        return self.stt_provider == "local"


class SettingsStore:
    def __init__(self, path: Path | None = None):
        self.path = path or data_dir() / "settings.json"

    def load(self) -> Settings:
        if not self.path.exists():
            return Settings()
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return Settings()
        known = {f.name for f in fields(Settings)}
        return Settings(**{k: v for k, v in raw.items() if k in known})

    def save(self, settings: Settings) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(asdict(settings), indent=2), encoding="utf-8")
        tmp.replace(self.path)
        try:
            os.chmod(self.path, 0o600)
        except OSError:
            pass
