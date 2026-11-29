from __future__ import annotations

import random

import flet as ft

from ... import content
from ... import levels as lv
from ...config import cache_dir
from ...services import news, speech
from .. import widgets as w
from .base import BaseView


class ListeningView(BaseView):
    skill = "listening"

    def prepare(self, **kwargs) -> None:
        if not self._built:
            self.mode = "news"
            self.lesson: dict | None = None
            self.list_area = ft.Container()
        super().prepare(**kwargs)

    # ---------------------------------------------------------------- picker
    def render(self) -> None:
        if self.lesson is not None:
            self._render_lesson()
            return
        selector = ft.SegmentedButton(
            selected=[self.mode],
            segments=[
                ft.Segment(value="news", label=ft.Text("Today's news"), icon=ft.Icon(ft.Icons.NEWSPAPER_ROUNDED)),
                ft.Segment(value="library", label=ft.Text("Library"), icon=ft.Icon(ft.Icons.LOCAL_LIBRARY_ROUNDED)),
                ft.Segment(value="radio", label=ft.Text("Real radio"), icon=ft.Icon(ft.Icons.RADIO_ROUNDED)),
            ],
            on_change=self._on_mode,
        )
        self.set(
            [
                w.header("Listening", f"Listen, then tell me if you understood. Your level: {self.level}.", f"Escucha y luego dime si entendiste. Tu nivel: {self.level}.", "listening"),
                selector,
                self.list_area,
            ]
        )
        self._fill_list()

    def _on_mode(self, e) -> None:
        self.mode = next(iter(e.control.selected), "news")
        self._fill_list()
        self.update()

    def _fill_list(self) -> None:
        if self.mode == "library":
            rows = [w.bilingual("Short recordings for each level. They include transcript and translation.", "Grabaciones cortas para cada nivel. Incluyen transcripción y traducción.", size=13)]
            for t in content.library(self.level):
                rows.append(
                    w.card(
                        ft.Row(
                            [
                                ft.Icon(ft.Icons.HEADPHONES_ROUNDED, color=w.SKILL_COLORS["listening"]),
                                ft.Text(t["title"], weight=ft.FontWeight.BOLD, expand=True),
                                w.level_chip(t["level"], small=True),
                            ],
                            spacing=12,
                        ),
                        on_click=lambda _, t=t: self.page.run_task(self._open_library, t),
                    )
                )
            self.list_area.content = ft.Column(rows, spacing=8)
        elif self.mode == "radio":
            self.list_area.content = w.card(
                ft.Column(
                    [
                        w.section_title("NPR News Now", ft.Icons.RADIO_ROUNDED),
                        w.bilingual(
                            "The latest 5-minute news bulletin from US public radio, at real speed. Recommended for B2 and above.",
                            "El último boletín de noticias de 5 minutos de la radio pública de EE. UU., a velocidad real. Recomendado desde B2.",
                            size=14,
                        ),
                        ft.FilledButton("Load the latest bulletin", icon=ft.Icons.DOWNLOAD_ROUNDED, on_click=self._open_radio),
                    ],
                    spacing=10,
                )
            )
        else:
            rows: list[ft.Control] = [
                w.bilingual(
                    "Pick a headline and the AI tutor turns it into a short radio report at your level, read by a natural voice.",
                    "Elige un titular y el tutor de IA lo convierte en un reportaje corto a tu nivel, leído por una voz natural.",
                    size=13,
                )
            ]
            if not self.tutor.available:
                rows.append(self.need_ai_notice())
            elif not self.app.news_cache:
                rows.append(ft.FilledTonalButton("Load today's headlines", icon=ft.Icons.REFRESH_ROUNDED, on_click=self._load_news))
            else:
                rows.append(ft.FilledButton("Surprise me", icon=ft.Icons.SHUFFLE_ROUNDED, on_click=lambda _: self.page.run_task(self._open_news, random.choice(self.app.news_cache[:20]))))
                for item in self.app.news_cache[:15]:
                    rows.append(
                        w.card(
                            ft.Column([ft.Text(item.title, weight=ft.FontWeight.BOLD), ft.Text(item.source, size=12, color=w.SKILL_COLORS["listening"])], spacing=2),
                            padding=12,
                            on_click=lambda _, it=item: self.page.run_task(self._open_news, it),
                        )
                    )
            self.list_area.content = ft.Column(rows, spacing=8)

    async def _load_news(self, _=None) -> None:
        self.list_area.content = w.loading("Downloading headlines...")
        self.update()
        try:
            items, _errors = await self.run_blocking(news.fetch_headlines, self.settings.enabled_sources or None)
            self.app.news_cache = items
        except Exception:  # noqa: BLE001
            self.toast("Could not download the news. Check your connection.", error=True)
        self._fill_list()
        self.update()

    # ---------------------------------------------------------------- open
    async def _open_library(self, t: dict) -> None:
        self.lesson = {
            "title": t["title"],
            "source": "Profesor library",
            "level": t["level"],
            "script": " ".join(t["paragraphs"]),
            "translation_es": " ".join(t["translation_es"]),
            "questions": t["questions"],
            "radio": False,
        }
        self._new_lesson_state()
        self.refresh()

    async def _open_news(self, item: news.NewsItem) -> None:
        self.list_area.content = w.loading(f"Writing a {self.level} news report about: {item.title}")
        self.update()
        try:
            script = await self.run_blocking(self.tutor.listening_script, self.level, item.title, item.summary or item.title, item.source)
        except Exception as e:  # noqa: BLE001
            self._fill_list()
            self.update()
            self.toast(str(e), error=True)
            return
        self.lesson = {
            "title": script.get("title") or item.title,
            "source": f"Based on {item.source}",
            "link": item.link,
            "level": self.level,
            "script": script.get("script", ""),
            "translation_es": script.get("translation_es", ""),
            "questions": script.get("questions", []),
            "radio": False,
        }
        self._new_lesson_state()
        self.refresh()

    async def _open_radio(self, _=None) -> None:
        self.list_area.content = w.loading("Downloading the latest bulletin (about 5 MB)...")
        self.update()
        try:
            item = await self.run_blocking(news.fetch_radio_bulletin)
            data = await self.run_blocking(news.download_audio, item.audio_url)
        except Exception as e:  # noqa: BLE001
            self._fill_list()
            self.update()
            self.toast(str(e) or "Could not load the radio bulletin.", error=True)
            return
        self.lesson = {
            "title": item.title,
            "source": item.source + (f" · {item.published}" if item.published else ""),
            "level": "C1",
            "script": "",
            "translation_es": "",
            "questions": [],
            "radio": True,
            "audio": data,
        }
        self._new_lesson_state()
        self.refresh()

    def _new_lesson_state(self) -> None:
        self.answer: str | None = None
        self.show_script = False
        self.explanation: dict | None = None
        self.played = False

    def _back(self, _=None) -> None:
        self.page.run_task(self.app.player.stop)
        self.lesson = None
        self.refresh()

    # ---------------------------------------------------------------- lesson
    def _render_lesson(self) -> None:
        L = self.lesson
        self.help_area = ft.Container(visible=False)
        play_row = [ft.FilledButton("Play", icon=ft.Icons.PLAY_ARROW_ROUNDED, on_click=lambda _: self.page.run_task(self._play, False))]
        if not L["radio"]:
            play_row.append(ft.FilledTonalButton("Play slowly", icon=ft.Icons.SLOW_MOTION_VIDEO_ROUNDED, on_click=lambda _: self.page.run_task(self._play, True)))
        play_row.append(ft.OutlinedButton("Stop", icon=ft.Icons.STOP_ROUNDED, on_click=lambda _: self.page.run_task(self.app.player.stop)))

        player = w.card(
            ft.Column(
                [
                    ft.Row([ft.Icon(ft.Icons.GRAPHIC_EQ_ROUNDED, color=w.SKILL_COLORS["listening"], size=36), ft.Column([ft.Text(L["title"], size=18, weight=ft.FontWeight.BOLD), ft.Text(L["source"], size=12, color=ft.Colors.ON_SURFACE_VARIANT)], expand=True, spacing=2), w.level_chip(L["level"], small=True)]),
                    ft.Row(play_row, wrap=True),
                    w.bilingual("Tip: listen at least twice before checking the transcript.", "Consejo: escucha al menos dos veces antes de mirar la transcripción.", size=13, italic=True),
                ],
                spacing=12,
            ),
            padding=20,
        )
        controls: list[ft.Control] = [ft.Row([ft.TextButton("Back", icon=ft.Icons.ARROW_BACK_ROUNDED, on_click=self._back)]), player]

        if self.answer is None:
            controls.append(
                w.card(
                    ft.Column(
                        [
                            w.bilingual("Did you understand the audio?", "¿Entendiste el audio?", size=16, weight=ft.FontWeight.W_500),
                            ft.Row(
                                [
                                    ft.OutlinedButton("Yes, I understood", icon=ft.Icon(ft.Icons.THUMB_UP_ROUNDED, color=ft.Colors.GREEN), on_click=lambda _: self.page.run_task(self._assess, "understood")),
                                    ft.OutlinedButton("More or less", icon=ft.Icon(ft.Icons.THUMBS_UP_DOWN_ROUNDED, color=ft.Colors.AMBER), on_click=lambda _: self.page.run_task(self._assess, "partly")),
                                    ft.OutlinedButton("No, it was hard", icon=ft.Icon(ft.Icons.THUMB_DOWN_ROUNDED, color=ft.Colors.RED), on_click=lambda _: self.page.run_task(self._assess, "not_understood")),
                                ],
                                wrap=True,
                            ),
                        ],
                        spacing=8,
                    )
                )
            )
        controls.append(self.help_area)

        if self.explanation:
            controls.append(self._explanation_card())

        if self.answer is not None or self.show_script:
            controls.append(self._transcript_card())
        elif L["script"]:
            controls.append(ft.Row([ft.TextButton("Show transcript", icon=ft.Icons.SUBJECT_ROUNDED, on_click=self._reveal)]))

        if self.answer is not None and L["questions"]:
            controls.append(w.card(ft.Column([w.section_title("Check your understanding", ft.Icons.QUIZ_ROUNDED), w.Quiz(L["questions"], on_done=self._quiz_done)], spacing=10)))
        self.set(controls)

    def _transcript_card(self) -> ft.Control:
        L = self.lesson
        if not L["script"]:
            if L["radio"]:
                if self.settings.has_stt:
                    return w.card(ft.Column([w.bilingual("Need the transcript? The app can transcribe the bulletin for you.", "¿Necesitas la transcripción? La app puede transcribir el boletín por ti.", size=14), ft.FilledTonalButton("Transcribe and explain", icon=ft.Icons.SUBTITLES_ROUNDED, on_click=lambda _: self.page.run_task(self._transcribe_radio))], spacing=8))
                return self.need_stt_notice()
            return ft.Container()
        return w.card(
            ft.Column(
                [w.section_title("Transcript", ft.Icons.SUBJECT_ROUNDED), w.bilingual(L["script"], L.get("translation_es") or None, size=16)],
                spacing=8,
            )
        )

    def _explanation_card(self) -> ft.Control:
        ex = self.explanation
        parts: list[ft.Control] = [w.section_title("What it meant", ft.Icons.LIGHTBULB_ROUNDED), w.bilingual(ex.get("simple_explanation", ""), ex.get("simple_explanation_es", ""), size=16)]
        if ex.get("key_phrases"):
            parts.append(ft.Text("Key phrases", weight=ft.FontWeight.W_600))
            for k in ex["key_phrases"]:
                parts.append(
                    ft.Row(
                        [
                            ft.Column([ft.Text(k.get("phrase", ""), weight=ft.FontWeight.BOLD, color=w.SKILL_COLORS["listening"]), w.bilingual(k.get("meaning", ""), k.get("meaning_es", ""), size=14)], spacing=2, expand=True),
                            ft.IconButton(ft.Icons.VOLUME_UP_ROUNDED, tooltip="Listen", on_click=lambda _, t=k.get("phrase", ""): self.page.run_task(self.play_text, t, True)),
                            ft.IconButton(ft.Icons.BOOKMARK_ADD_ROUNDED, tooltip="Save to my words", on_click=lambda _, k=k: self._save_phrase(k)),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    )
                )
        if ex.get("sentences"):
            tiles = []
            for s in ex["sentences"]:
                tiles.append(
                    ft.Container(
                        ft.Column(
                            [
                                ft.Row([ft.Text(s.get("sentence", ""), weight=ft.FontWeight.W_500, expand=True, selectable=True), ft.IconButton(ft.Icons.VOLUME_UP_ROUNDED, icon_size=18, on_click=lambda _, t=s.get("sentence", ""): self.page.run_task(self.play_text, t, True))]),
                                w.bilingual("= " + s.get("paraphrase", ""), s.get("translation_es", ""), size=14, italic=True),
                            ],
                            spacing=2,
                        ),
                        padding=ft.Padding.symmetric(vertical=6),
                    )
                )
            parts.append(ft.ExpansionTile(title=ft.Text("Sentence by sentence"), leading=ft.Icon(ft.Icons.FORMAT_LIST_NUMBERED_ROUNDED), controls=tiles))
        return w.card(ft.Column(parts, spacing=10))

    # ---------------------------------------------------------------- actions
    async def _play(self, slow: bool) -> None:
        L = self.lesson
        self.played = True
        if L["radio"]:
            try:
                await self.app.player.play(L["audio"])
            except Exception as e:  # noqa: BLE001
                self.toast(f"Audio error: {e}", error=True)
        else:
            await self.play_text(L["script"], slow=slow)

    def _reveal(self, _=None) -> None:
        self.show_script = True
        self.refresh()

    async def _assess(self, answer: str) -> None:
        L = self.lesson
        self.answer = answer
        self.record("radio" if L["radio"] else "audio", L["title"], lv.FEEDBACK_POINTS[answer], {"self_assessment": answer})
        self.refresh()
        if answer != "understood":
            await self._explain()

    async def _explain(self) -> None:
        L = self.lesson
        if not L["script"]:
            return  # radio without transcript: the transcript card offers transcription
        if not self.tutor.available:
            self.help_area.content = w.notice(
                "Read the transcript and the translation below. With the AI tutor (Settings) you also get a simple explanation of each sentence.",
                "Lee la transcripción y la traducción abajo. Con el tutor de IA (Ajustes) también recibes una explicación simple de cada oración.",
                "info",
            )
            self.help_area.visible = True
            self.update()
            return

        async def go():
            return await self.run_blocking(self.tutor.explain_listening, self.level, L["script"], self.answer or "partly")

        result = await self.guarded(self.help_area, "Your teacher is preparing an explanation...", go)
        if result:
            self.explanation = result
            self.refresh()

    async def _transcribe_radio(self) -> None:
        L = self.lesson
        path = cache_dir() / "radio_bulletin.mp3"
        path.write_bytes(L["audio"])

        async def go():
            return await self.run_blocking(speech.transcribe, self.settings, str(path))

        text = await self.guarded(self.help_area, "Transcribing the bulletin (this can take a minute)...", go)
        if text:
            L["script"] = text
            self.help_area.visible = False
            self.refresh()
            if self.answer != "understood":
                await self._explain()

    def _save_phrase(self, k: dict) -> None:
        added = self.db.add_word(k.get("phrase", ""), k.get("meaning_es", ""), k.get("meaning", ""), "", self.lesson["title"])
        self.toast("Saved to your words." if added else "Already in your words.")

    def _quiz_done(self, correct: int, total: int) -> None:
        self.record("quiz", f"Quiz: {self.lesson['title']}", lv.points_for_quiz(correct, total), {"correct": correct, "total": total})
