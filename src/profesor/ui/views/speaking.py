from __future__ import annotations

import random
import time

import flet as ft

from ... import content
from ... import levels as lv
from ...config import cache_dir
from ...services import speech
from .. import theme as th
from .. import widgets as w
from .base import BaseView


class SpeakingView(BaseView):
    skill = "speaking"

    def prepare(self, **kwargs) -> None:
        if not self._built:
            self.mode = "read"
            self.recording = False
            prompts = content.speaking_prompts(self.level)
            self.sentences = list(prompts["sentences"])
            random.shuffle(self.sentences)
            self.sentence_idx = 0
            q = random.choice(prompts["questions"])
            self.question = {"en": q["q"], "es": q["es"]}
            self.result: ft.Control | None = None
            self.started_at = 0.0
        super().prepare(**kwargs)

    def render(self) -> None:
        selector = ft.SegmentedButton(
            selected=[self.mode],
            segments=[
                ft.Segment(value="read", label=ft.Text("Pronunciation"), icon=ft.Icon(ft.Icons.GRAPHIC_EQ_ROUNDED)),
                ft.Segment(value="talk", label=ft.Text("Role-plays"), icon=ft.Icon(ft.Icons.FORUM_OUTLINED)),
            ],
            on_change=self._on_mode,
            show_selected_icon=False,
        )
        controls: list[ft.Control] = [
            w.header("Speaking", f"Practise what you say at work and receive feedback from your AI coach. Current level: {self.level}.", f"Practica lo que dices en el trabajo y recibe retroalimentación de tu coach de IA. Nivel actual: {self.level}.", "speaking"),
            selector,
        ]
        if not self.settings.has_stt:
            controls.append(self.need_stt_notice())
        elif self.app.is_web:
            controls.append(w.notice("Recording works in the Mac and Windows apps (not in the browser preview).", "La grabación funciona en las apps de Mac y Windows (no en la vista del navegador).", "warn"))
        controls.append(self._task_card())
        self.result_area = ft.Container(content=self.result, visible=self.result is not None)
        self.status_area = ft.Container(visible=False)
        controls += [self.status_area, self.result_area]
        self.set(controls)

    def _on_mode(self, e) -> None:
        self.mode = next(iter(e.control.selected), "read")
        self.result = None
        self.refresh()

    def _record_button(self) -> ft.Control:
        if self.recording:
            return ft.FilledButton(
                "Stop and check",
                icon=ft.Icons.STOP_CIRCLE_ROUNDED,
                on_click=self._toggle_record,
                style=ft.ButtonStyle(bgcolor=th.DANGER, color=ft.Colors.WHITE, padding=ft.Padding.symmetric(horizontal=22, vertical=16)),
            )
        if not self.settings.has_stt:
            return ft.FilledButton("Record", icon=ft.Icons.MIC_OFF_ROUNDED, disabled=True)
        return ft.FilledButton(
            "Record",
            icon=ft.Icons.MIC_ROUNDED,
            on_click=self._toggle_record,
            style=ft.ButtonStyle(bgcolor=w.SKILL_COLORS["speaking"], color=ft.Colors.WHITE, padding=ft.Padding.symmetric(horizontal=22, vertical=16)),
        )

    def _task_card(self) -> ft.Control:
        if self.mode == "read":
            sentence = self.sentences[self.sentence_idx % len(self.sentences)]
            body = [
                ft.Row([ft.Text(f"Sentence {self.sentence_idx % len(self.sentences) + 1} of {len(self.sentences)}", color=ft.Colors.ON_SURFACE_VARIANT, expand=True), w.level_chip(self.level, small=True)]),
                w.bilingual("Listen to the model, then press Record and read the sentence aloud with a confident, steady pace.", "Escucha el modelo, luego presiona Record y lee la oración en voz alta, con un ritmo seguro y constante.", size=14),
                ft.Container(ft.Text(sentence, size=22, weight=ft.FontWeight.W_500, selectable=True), padding=ft.Padding.symmetric(vertical=10)),
                ft.Row(
                    [
                        ft.OutlinedButton("Listen", icon=ft.Icons.VOLUME_UP_ROUNDED, on_click=lambda _: self.page.run_task(self.play_text, sentence)),
                        ft.OutlinedButton("Slowly", icon=ft.Icons.SLOW_MOTION_VIDEO_ROUNDED, on_click=lambda _: self.page.run_task(self.play_text, sentence, True)),
                        self._record_button(),
                    ],
                    wrap=True,
                ),
                ft.Row(
                    [
                        ft.TextButton("Next sentence", icon=ft.Icons.SKIP_NEXT_ROUNDED, on_click=self._next_sentence),
                        ft.TextButton("New sentences (AI)", icon=ft.Icons.AUTO_AWESOME_ROUNDED, on_click=self._ai_sentences) if self.tutor.available else ft.Container(),
                    ],
                    wrap=True,
                ),
            ]
        else:
            body = [
                ft.Row([ft.Text("Respond out loud (30-90 seconds)", color=ft.Colors.ON_SURFACE_VARIANT, expand=True), w.level_chip(self.level, small=True)]),
                w.bilingual(self.question["en"], self.question.get("es"), size=20, weight=ft.FontWeight.W_500),
                ft.Row(
                    [
                        ft.OutlinedButton("Listen", icon=ft.Icons.VOLUME_UP_ROUNDED, on_click=lambda _: self.page.run_task(self.play_text, self.question["en"])),
                        self._record_button(),
                    ],
                    wrap=True,
                ),
                ft.TextButton("Another scenario", icon=ft.Icons.SHUFFLE_ROUNDED, on_click=self._new_question),
            ]
            if not self.tutor.available:
                body.append(self.need_ai_notice())
        return w.card(ft.Column(body, spacing=10), padding=20)

    def _next_sentence(self, _=None) -> None:
        self.sentence_idx += 1
        self.result = None
        self.refresh()

    def _new_question(self, _=None) -> None:
        q = random.choice(content.speaking_prompts(self.level)["questions"])
        self.question = {"en": q["q"], "es": q["es"]}
        self.result = None
        self.refresh()

    async def _ai_sentences(self, _=None) -> None:
        async def go():
            return await self.run_blocking(self.tutor.speaking_task, self.level)

        task = await self.guarded(self.status_area, "Creating new sentences...", go)
        if task and task.get("sentences"):
            self.sentences = task["sentences"]
            self.sentence_idx = 0
            if task.get("question"):
                self.question = {"en": task["question"], "es": task.get("question_es", "")}
            self.result = None
            self.refresh()

    # ---------------------------------------------------------------- recording
    async def _toggle_record(self, _=None) -> None:
        rec = self.app.get_recorder()
        if not self.recording:
            await self.app.player.stop()
            try:
                if not await rec.has_permission():
                    self.toast("Microphone permission was denied. Enable it in your device settings.", error=True)
                    return
                self._rec_path = cache_dir() / f"speech_{int(time.time())}.wav"
                ok = await rec.start_recording(output_path=str(self._rec_path))
            except Exception as e:  # noqa: BLE001
                self.toast(f"Could not start recording: {e}", error=True)
                return
            if ok is False:
                self.toast("Could not start recording.", error=True)
                return
            self.recording = True
            self.started_at = time.time()
            self.result = None
            self.refresh()
            return

        self.recording = False
        try:
            path = await rec.stop_recording()
        except Exception as e:  # noqa: BLE001
            self.refresh()
            self.toast(f"Could not stop recording: {e}", error=True)
            return
        self.refresh()
        if time.time() - self.started_at < 1.0:
            self.toast("That was too short. Hold on a bit longer.", error=True)
            return
        await self._process(path or str(self._rec_path))

    async def _process(self, path: str) -> None:
        if path.startswith("blob:"):
            self.toast("Recording in the browser preview cannot be transcribed. Use the Mac or Windows app.", error=True)
            return

        async def transcribe():
            return await self.run_blocking(speech.transcribe, self.settings, path)

        heard = await self.guarded(self.status_area, "Listening to your recording...", transcribe)
        if heard is None:
            return
        if not heard.strip():
            self.status_area.content = w.notice("I couldn't hear any words. Speak a little louder and closer to the microphone.", "No pude oír palabras. Habla un poco más fuerte y cerca del micrófono.", "warn")
            self.update()
            return
        if self.mode == "read":
            await self._process_read(heard)
        else:
            await self._process_talk(heard)

    async def _process_read(self, heard: str) -> None:
        sentence = self.sentences[self.sentence_idx % len(self.sentences)]
        cmp = speech.compare_reading(sentence, heard)
        pct = round(cmp["accuracy"] * 100)
        spans = []
        for word, status in cmp["tokens"]:
            spans.append(
                ft.TextSpan(
                    word + " ",
                    style=ft.TextStyle(
                        color=th.SUCCESS if status == "ok" else th.DANGER,
                        weight=ft.FontWeight.BOLD,
                        decoration=None if status == "ok" else ft.TextDecoration.UNDERLINE,
                    ),
                )
            )
        parts: list[ft.Control] = [
            ft.Row([w.section_title("Your reading", ft.Icons.GRADING_ROUNDED), ft.Container(expand=True), ft.Text(f"{pct}% accurate", size=18, weight=ft.FontWeight.BOLD, color=th.SUCCESS if pct >= 85 else (th.WARNING if pct >= 60 else th.DANGER))]),
            ft.Text(spans=spans, size=20),
            ft.Text(f"I heard: “{heard}”", italic=True, color=ft.Colors.ON_SURFACE_VARIANT, selectable=True),
        ]
        if cmp["missed"]:
            parts.append(w.bilingual("Red words were not recognised. Listen to them and try again.", "Las palabras en rojo no se reconocieron. Escúchalas e intenta de nuevo.", size=14))
            parts.append(
                ft.Row(
                    [ft.OutlinedButton(m, icon=ft.Icons.VOLUME_UP_ROUNDED, on_click=lambda _, m=m: self.page.run_task(self.play_text, m, True)) for m in cmp["missed"][:8]],
                    wrap=True,
                )
            )
        else:
            parts.append(w.notice("Every word was recognised clearly.", "Todas las palabras se reconocieron con claridad.", "ok"))
        self.result = w.card(ft.Column(parts, spacing=10), padding=20)
        delta = 10 if pct >= 90 else (5 if pct >= 70 else -3)
        self.record("read_aloud", sentence, delta, {"accuracy": cmp["accuracy"], "heard": heard})
        self._show_result()

        if cmp["missed"] and self.tutor.available:
            async def tips():
                return await self.run_blocking(self.tutor.evaluate_speaking, self.level, heard, "read_aloud", sentence, "", cmp["missed"])

            fb = await self.guarded(self.status_area, "Your coach is preparing pronunciation guidance...", tips)
            if fb:
                self.status_area.visible = False
                self.result = ft.Column([self.result, self._feedback_card(fb, read_mode=True)], spacing=10)
                self._show_result()

    async def _process_talk(self, heard: str) -> None:
        transcript = w.card(ft.Column([w.section_title("What you said", ft.Icons.RECORD_VOICE_OVER_ROUNDED), ft.Text(heard, size=16, selectable=True)], spacing=8))
        self.result = transcript
        self._show_result()
        if not self.tutor.available:
            return

        async def evaluate():
            return await self.run_blocking(self.tutor.evaluate_speaking, self.level, heard, "talk", "", self.question["en"])

        fb = await self.guarded(self.status_area, "Your coach is reviewing your answer...", evaluate)
        if not fb:
            return
        self.status_area.visible = False
        self.result = ft.Column([transcript, self._feedback_card(fb, read_mode=False)], spacing=10)
        delta = lv.points_for_ai_estimate(self.level, fb.get("estimated_level"), fb.get("score"))
        self.record("conversation", self.question["en"], delta, {"score": fb.get("score"), "estimated_level": fb.get("estimated_level")})
        self._show_result()

    def _show_result(self) -> None:
        self.result_area.content = self.result
        self.result_area.visible = True
        self.update()

    def _feedback_card(self, fb: dict, read_mode: bool) -> ft.Control:
        parts: list[ft.Control] = [ft.Row([w.section_title("Coach feedback", ft.Icons.SUPPORT_AGENT_ROUNDED), ft.Container(expand=True)] + ([] if read_mode else [ft.Text(f"{fb.get('score', 0)}/100", weight=ft.FontWeight.BOLD), w.level_chip(fb.get("estimated_level", self.level), small=True)]))]
        parts.append(w.bilingual(fb.get("feedback", ""), fb.get("feedback_es", "")))
        if not read_mode and fb.get("corrected_version"):
            parts.append(ft.Text("Corrected version", weight=ft.FontWeight.W_600))
            parts.append(ft.Container(ft.Text(fb["corrected_version"], selectable=True, size=15), bgcolor=ft.Colors.with_opacity(0.06, th.SUCCESS), border=ft.Border.only(left=ft.BorderSide(3, th.SUCCESS)), border_radius=6, padding=12))
        for g in fb.get("grammar_issues", []):
            parts.append(
                ft.Column(
                    [
                        w.correction(g.get("original", ""), g.get("correction", "")),
                        w.bilingual(g.get("explanation", ""), g.get("explanation_es", ""), size=14),
                    ],
                    spacing=2,
                )
            )
        if fb.get("pronunciation_tips"):
            parts.append(ft.Text("Pronunciation", weight=ft.FontWeight.W_600))
            for t in fb["pronunciation_tips"]:
                parts.append(
                    ft.Row(
                        [
                            ft.IconButton(ft.Icons.VOLUME_UP_ROUNDED, on_click=lambda _, wd=t.get("word", ""): self.page.run_task(self.play_text, wd, True)),
                            ft.Column([ft.Text(t.get("word", ""), weight=ft.FontWeight.BOLD), w.bilingual(t.get("tip", ""), t.get("tip_es", ""), size=14)], spacing=2, expand=True),
                        ],
                        vertical_alignment=ft.CrossAxisAlignment.START,
                    )
                )
        if fb.get("register_feedback"):
            parts.append(ft.Text("Professional impact", weight=ft.FontWeight.W_600))
            parts.append(w.bilingual(fb["register_feedback"], fb.get("register_feedback_es", ""), size=14))
        if not read_mode and fb.get("natural_alternative"):
            parts.append(
                ft.Row(
                    [
                        ft.Column([ft.Text("How an experienced manager might say it", weight=ft.FontWeight.W_600), ft.Text(fb["natural_alternative"], italic=True, selectable=True)], spacing=2, expand=True),
                        ft.IconButton(ft.Icons.VOLUME_UP_ROUNDED, on_click=lambda _: self.page.run_task(self.play_text, fb["natural_alternative"])),
                    ]
                )
            )
        if not read_mode and fb.get("follow_up_question"):
            parts.append(
                w.notice(
                    "Follow-up: " + fb["follow_up_question"],
                    fb.get("follow_up_question_es", ""),
                    "info",
                    ft.TextButton("Respond to follow-up", icon=ft.Icons.MIC_ROUNDED, on_click=lambda _: self._follow_up(fb)),
                )
            )
        return w.card(ft.Column(parts, spacing=10), padding=20)

    def _follow_up(self, fb: dict) -> None:
        self.question = {"en": fb["follow_up_question"], "es": fb.get("follow_up_question_es", "")}
        self.result = None
        self.refresh()
        self.page.run_task(self.app.scroll_top)
