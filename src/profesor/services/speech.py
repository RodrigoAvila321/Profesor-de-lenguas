"""Voice services: speech-to-text (your voice -> text) and text-to-speech (audio lessons).

STT providers:  OpenAI (cloud) | local Whisper (desktop, optional `faster-whisper`)
TTS providers:  Microsoft Edge neural voices (free, no key) | OpenAI TTS
"""

from __future__ import annotations

import asyncio
import hashlib
import re
from pathlib import Path

from ..config import Settings, cache_dir


class SpeechError(Exception):
    """A user-presentable error."""


# ---------------------------------------------------------------------------
# Speech to text
# ---------------------------------------------------------------------------


def transcribe(settings: Settings, audio_path: str) -> str:
    """Blocking. Run it in a thread from the UI."""
    path = Path(audio_path)
    if not path.exists() or path.stat().st_size < 1000:
        raise SpeechError("The recording is empty. Hold the button a bit longer and speak clearly.")

    if settings.stt_provider == "openai":
        if not settings.has_openai:
            raise SpeechError("Add your OpenAI API key in Settings to use speech recognition.")
        return _transcribe_openai(settings, path)
    if settings.stt_provider == "local":
        return _transcribe_local(settings, path)
    raise SpeechError("Speech recognition is disabled. Choose a provider in Settings.")


def _transcribe_openai(settings: Settings, path: Path) -> str:
    import openai

    client = openai.OpenAI(api_key=settings.openai_api_key.strip(), max_retries=2, timeout=120.0)
    try:
        with path.open("rb") as f:
            result = client.audio.transcriptions.create(
                model=settings.openai_stt_model or "gpt-4o-transcribe",
                file=f,
                language="en",
            )
    except openai.AuthenticationError as e:
        raise SpeechError("Your OpenAI API key is not valid. Check it in Settings.") from e
    except openai.RateLimitError as e:
        raise SpeechError("OpenAI rate limit or quota reached. Try again later.") from e
    except openai.APIConnectionError as e:
        raise SpeechError("No connection to the speech service. Check your internet.") from e
    except openai.APIStatusError as e:
        raise SpeechError(f"The speech service had a problem ({e.status_code}).") from e
    return (getattr(result, "text", "") or "").strip()


_whisper_model = None


def _transcribe_local(settings: Settings, path: Path) -> str:
    global _whisper_model
    try:
        from faster_whisper import WhisperModel  # optional dependency (desktop only)
    except ImportError as e:
        raise SpeechError(
            "Local Whisper is not installed. On Windows run: pip install faster-whisper "
            "(or choose OpenAI in Settings)."
        ) from e
    if _whisper_model is None:
        _whisper_model = WhisperModel(settings.local_whisper_model or "base.en", device="cpu", compute_type="int8")
    segments, _info = _whisper_model.transcribe(str(path), language="en", beam_size=5)
    return " ".join(s.text.strip() for s in segments).strip()


# ---------------------------------------------------------------------------
# Text to speech
# ---------------------------------------------------------------------------


def _cache_path(*parts: str) -> Path:
    key = hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()[:24]
    return cache_dir() / f"tts_{key}.mp3"


async def synthesize(
    settings: Settings, text: str, slow: bool = False, voice: str | None = None, provider: str | None = None
) -> bytes:
    """Return MP3 bytes for `text`. Results are cached on disk.

    `provider` forces "edge" (free) or "openai"; by default it follows the settings."""
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        raise SpeechError("Nothing to read.")
    provider = provider or _provider(settings)
    voice = voice or (settings.openai_tts_voice if provider == "openai" else settings.voice)
    cached = _cache_path(provider, voice, "slow" if slow else "normal", text)
    if cached.exists() and cached.stat().st_size > 0:
        return cached.read_bytes()

    if provider == "openai":
        data = await asyncio.to_thread(_tts_openai, settings, text, slow, voice)
    else:
        data = await _tts_edge(voice, text, slow)
    if not data:
        raise SpeechError("Could not generate the audio. Check your internet connection.")
    cached.write_bytes(data)
    return data


async def _tts_edge(voice: str, text: str, slow: bool) -> bytes:
    try:
        import edge_tts
    except ImportError as e:
        raise SpeechError("The free voice engine is not available on this device. Choose OpenAI TTS in Settings.") from e
    communicate = edge_tts.Communicate(text, voice or "en-US-AriaNeural", rate="-25%" if slow else "+0%")
    chunks: list[bytes] = []
    try:
        async for chunk in communicate.stream():
            if chunk.get("type") == "audio" and chunk.get("data"):
                chunks.append(chunk["data"])
    except Exception as e:  # network errors from aiohttp / service errors
        raise SpeechError("Could not reach the voice service. Check your internet connection.") from e
    return b"".join(chunks)


def _provider(settings: Settings) -> str:
    if settings.tts_provider == "openai" and settings.has_openai:
        return "openai"
    return "edge"


EDGE_VOICES = {
    "female": ["en-US-AriaNeural", "en-GB-SoniaNeural", "en-AU-NatashaNeural"],
    "male": ["en-GB-RyanNeural", "en-US-GuyNeural"],
}
OPENAI_VOICES = {"female": ["nova", "shimmer"], "male": ["onyx", "echo"]}


def dialogue_voices(settings: Settings, genders: tuple[str | None, str | None] = (None, None)) -> tuple[str, str]:
    """Two clearly different voices for speakers A and B, matching their gender when known."""
    openai_mode = _provider(settings) == "openai"
    pool = OPENAI_VOICES if openai_mode else EDGE_VOICES
    preferred = [settings.openai_tts_voice] if openai_mode else [settings.voice, settings.second_voice]

    def pick(gender: str | None, taken: str | None) -> str:
        candidates = pool.get(gender or "", []) or [v for vs in pool.values() for v in vs]
        for v in preferred + candidates:
            if v and v != taken and (not gender or v in pool.get(gender, [])):
                return v
        return next(v for vs in pool.values() for v in vs if v != taken)

    if genders == (None, None):
        a = (settings.openai_tts_voice or "alloy") if openai_mode else (settings.voice or "en-US-AriaNeural")
        b = pick(None, a) if openai_mode else (settings.second_voice or "en-GB-RyanNeural")
        if b == a:
            b = pick(None, a)
        return a, b
    a = pick(genders[0], None)
    return a, pick(genders[1], a)


async def synthesize_dialogue(
    settings: Settings, lines: list[tuple[str, str]], slow: bool = False, genders: tuple[str | None, str | None] = (None, None)
) -> bytes:
    """MP3 for a conversation: `lines` is [(speaker "A"|"B", text)], each speaker with its own voice.

    MP3 frames can be concatenated, so each line is synthesised (and cached) separately.
    """
    voice_a, voice_b = dialogue_voices(settings, genders)
    parts = []
    for speaker, text in lines:
        if text.strip():
            parts.append(await synthesize(settings, text, slow=slow, voice=voice_b if speaker == "B" else voice_a))
    if not parts:
        raise SpeechError("Nothing to read.")
    return b"".join(parts)


def _tts_openai(settings: Settings, text: str, slow: bool, voice: str | None = None) -> bytes:
    import openai

    client = openai.OpenAI(api_key=settings.openai_api_key.strip(), max_retries=2, timeout=120.0)
    try:
        response = client.audio.speech.create(
            model="gpt-4o-mini-tts",
            voice=voice or settings.openai_tts_voice or "alloy",
            input=text[:4000],
            speed=0.8 if slow else 1.0,
            response_format="mp3",
        )
    except openai.OpenAIError as e:
        raise SpeechError(f"OpenAI TTS failed: {e}") from e
    return response.read()


# ---------------------------------------------------------------------------
# Comparing what was said with what was expected (read-aloud exercises)
# ---------------------------------------------------------------------------

_NUMBER_WORDS = {
    "0": "zero", "1": "one", "2": "two", "3": "three", "4": "four", "5": "five",
    "6": "six", "7": "seven", "8": "eight", "9": "nine", "10": "ten",
}


def normalize_words(text: str) -> list[str]:
    text = text.lower().replace("’", "'")
    words = re.findall(r"[a-z0-9']+", text)
    return [_NUMBER_WORDS.get(w, w) for w in words]


def compare_reading(expected: str, heard: str) -> dict:
    """Word-level alignment between the target sentence and the transcript.

    Returns {"accuracy": 0..1, "tokens": [(word, status)], "missed": [...], "extra": [...]}
    where status is "ok", "missed" (not heard / misheard) for expected words.
    """
    from difflib import SequenceMatcher

    exp_display = re.findall(r"[A-Za-z0-9'’]+", expected)
    exp = normalize_words(expected)
    got = normalize_words(heard)
    # exp_display and exp have the same length (same tokenisation)
    sm = SequenceMatcher(a=exp, b=got, autojunk=False)
    status = ["missed"] * len(exp)
    extra: list[str] = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for i in range(i1, i2):
                status[i] = "ok"
        elif tag in ("insert", "replace"):
            extra.extend(got[j1:j2])
    ok = status.count("ok")
    missed = [exp_display[i] for i, s in enumerate(status) if s == "missed"]
    return {
        "accuracy": ok / len(exp) if exp else 0.0,
        "tokens": list(zip(exp_display, status)),
        "missed": missed,
        "extra": extra,
    }
