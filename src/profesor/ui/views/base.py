from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Any, Callable

import flet as ft

from ...services.ai import TutorError
from ...services.news import NewsError
from ...services.speech import SpeechError
from .. import widgets as w

if TYPE_CHECKING:
    from ..app import App

USER_ERRORS = (TutorError, SpeechError, NewsError)


class BaseView:
    skill = ""

    def __init__(self, app: "App"):
        self.app = app
        self.page = app.page
        self.root = ft.Column(spacing=14, tight=True, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        self._built = False

    # Called before the view is attached; build once (state survives tab switches).
    def prepare(self, **kwargs) -> None:
        if not self._built:
            self._built = True
            self.render()

    async def on_show(self) -> None:
        pass

    def render(self) -> None:
        raise NotImplementedError

    def set(self, controls: list[ft.Control]) -> None:
        self.root.controls = controls

    def refresh(self) -> None:
        self.render()
        self.update()

    def update(self) -> None:
        try:
            self.root.update()
        except Exception:  # noqa: BLE001 - view may not be mounted
            pass

    @property
    def settings(self):
        return self.app.settings

    @property
    def db(self):
        return self.app.db

    @property
    def tutor(self):
        return self.app.tutor

    @property
    def level(self) -> str:
        return self.db.level_of(self.skill) if self.skill else self.db.overall_level()

    async def run_blocking(self, fn: Callable[..., Any], *args, **kwargs):
        return await asyncio.to_thread(fn, *args, **kwargs)

    def toast(self, msg: str, error: bool = False) -> None:
        w.snack(self.page, msg, error)

    def record(self, kind: str, title: str, delta: int, result: dict | None = None) -> dict:
        info = self.db.record_activity(self.skill, kind, title, delta, result)
        msg = w.level_up_message(info, self.skill)
        if msg:
            self.toast(msg)
        return info

    async def guarded(self, area: ft.Container, waiting: str, coro_fn, *args):
        """Show a spinner in `area`, run the coroutine, show a friendly error on failure."""
        area.content = w.loading(waiting)
        area.visible = True
        self.update()
        try:
            return await coro_fn(*args)
        except USER_ERRORS as e:
            area.content = w.notice(str(e), kind="error")
            self.update()
        except Exception as e:  # noqa: BLE001 - never crash the UI
            area.content = w.notice(f"Something went wrong: {e}", "Algo salió mal. Intenta de nuevo.", kind="error")
            self.update()
        return None

    def need_ai_notice(self) -> ft.Control:
        return w.notice(
            "This feature uses the AI coach. Add your Anthropic API key in Settings.",
            "Esta función usa el coach de IA. Agrega tu clave de API de Anthropic en Ajustes.",
            "warn",
            ft.TextButton("Open Settings", icon=ft.Icons.SETTINGS, on_click=lambda _: self.page.run_task(self.app.go, "settings")),
        )

    def need_stt_notice(self) -> ft.Control:
        return w.notice(
            "Speech recognition is not configured. Add an OpenAI key or choose local Whisper (Windows) in Settings.",
            "El reconocimiento de voz no está configurado. Agrega una clave de OpenAI o elige Whisper local (Windows) en Ajustes.",
            "warn",
            ft.TextButton("Open Settings", icon=ft.Icons.SETTINGS, on_click=lambda _: self.page.run_task(self.app.go, "settings")),
        )

    async def play_text(self, text: str, slow: bool = False) -> None:
        from ...services.speech import synthesize

        try:
            data = await synthesize(self.settings, text, slow=slow)
            await self.app.player.play(data)
        except SpeechError as e:
            self.toast(str(e), error=True)
        except Exception as e:  # noqa: BLE001
            self.toast(f"Audio error: {e}", error=True)
