"""'Check for updates' dialog: quick code updates, or the full installer when required."""

from __future__ import annotations

import asyncio
import sys
from typing import TYPE_CHECKING

import flet as ft

from ..services import updater
from . import theme as th
from . import widgets as w

if TYPE_CHECKING:
    from .app import App


class UpdateDialog:
    def __init__(self, app: "App"):
        self.app = app
        self.page = app.page
        self.body = ft.Container(width=460)
        self.actions_row = ft.Row(alignment=ft.MainAxisAlignment.END, wrap=True)
        self.dialog = ft.AlertDialog(
            modal=True,
            title=ft.Row([ft.Icon(ft.Icons.SYSTEM_UPDATE_ALT_ROUNDED, color=th.NAVY), ft.Text("App updates", weight=ft.FontWeight.W_700)], spacing=10),
            content=self.body,
            actions=[self.actions_row],
        )
        self.info: updater.UpdateInfo | None = None

    def open(self) -> None:
        self._set(w.loading("Checking GitHub for the latest published version..."), [self._close_btn()])
        self.page.show_dialog(self.dialog)
        self.page.run_task(self._check)

    # ------------------------------------------------------------------ helpers
    def _set(self, content: ft.Control, actions: list[ft.Control]) -> None:
        self.body.content = content
        self.actions_row.controls = actions
        try:
            self.dialog.update()
        except Exception:  # noqa: BLE001 - not mounted yet
            pass

    def _close_btn(self, label: str = "Close") -> ft.Control:
        return ft.TextButton(label, on_click=lambda _: self.page.pop_dialog())

    def _current_line(self) -> ft.Control:
        return ft.Text(f"Installed version: {updater.running_version()}", size=13, color=w.MUTED)

    def _notes(self, info: updater.UpdateInfo) -> list[ft.Control]:
        if not info.notes:
            return []
        return [w.overline("What's new"), w.bilingual(info.notes, info.notes_es, size=14)]

    # ------------------------------------------------------------------ flow
    async def _check(self) -> None:
        try:
            info = await asyncio.to_thread(updater.check)
        except updater.UpdateError as e:
            self._set(ft.Column([self._current_line(), w.notice(str(e), kind="warn")], tight=True, spacing=10), [self._close_btn()])
            return
        except Exception as e:  # noqa: BLE001
            self._set(ft.Column([self._current_line(), w.notice(f"Could not check for updates: {e}", kind="error")], tight=True, spacing=10), [self._close_btn()])
            return
        self.info = info
        if info.status == "up_to_date":
            self._set(
                ft.Column([w.notice(f"You have the latest version ({info.current}).", f"Tienes la versión más reciente ({info.current}).", "ok")], tight=True),
                [self._close_btn()],
            )
        elif info.status == "quick":
            self._set(
                ft.Column(
                    [
                        ft.Text(f"Version {info.version} is available", size=17, weight=ft.FontWeight.W_700),
                        self._current_line(),
                        *self._notes(info),
                        w.bilingual(
                            "Quick update: downloads only the new code (a few seconds). Your progress and settings are kept.",
                            "Actualización rápida: descarga solo el código nuevo (unos segundos). Tu progreso y tus ajustes se mantienen.",
                            size=13,
                            color=w.MUTED,
                        ),
                    ],
                    tight=True,
                    spacing=8,
                ),
                [self._close_btn("Later"), ft.FilledButton("Update now", icon=ft.Icons.DOWNLOAD_ROUNDED, on_click=lambda _: self.page.run_task(self._install))],
            )
        else:
            url = updater.installer_for_platform(info, sys.platform)
            self._set(
                ft.Column(
                    [
                        ft.Text(f"Version {info.version} requires a new installer", size=17, weight=ft.FontWeight.W_700),
                        self._current_line(),
                        *self._notes(info),
                        w.bilingual(
                            "This version includes new components, so it cannot be applied as a quick update. Download the new installer and replace the current app; your progress is kept.",
                            "Esta versión incluye componentes nuevos, así que no se puede aplicar como actualización rápida. Descarga el nuevo instalador y reemplaza la app actual; tu progreso se mantiene.",
                            size=13,
                        ),
                    ],
                    tight=True,
                    spacing=8,
                ),
                [self._close_btn("Later"), ft.FilledButton("Download installer", icon=ft.Icons.OPEN_IN_NEW_ROUNDED, url=url)],
            )

    async def _install(self) -> None:
        info = self.info
        self._set(w.loading(f"Downloading and verifying version {info.version}..."), [])
        try:
            await asyncio.to_thread(updater.download_and_install, info)
        except updater.UpdateError as e:
            self._set(ft.Column([w.notice(str(e), kind="error")], tight=True), [self._close_btn()])
            return
        except Exception as e:  # noqa: BLE001
            self._set(ft.Column([w.notice(f"The update could not be installed: {e}", kind="error")], tight=True), [self._close_btn()])
            return
        actions = [self._close_btn("Later")]
        if not self.page.web:
            actions.append(ft.FilledButton("Close app now", icon=ft.Icons.POWER_SETTINGS_NEW_ROUNDED, on_click=lambda _: self.page.run_task(self._close_app)))
        self._set(
            ft.Column(
                [
                    w.notice(
                        f"Version {info.version} is installed. Close and reopen the app to start using it.",
                        f"La versión {info.version} quedó instalada. Cierra y vuelve a abrir la app para empezar a usarla.",
                        "ok",
                    )
                ],
                tight=True,
            ),
            actions,
        )

    async def _close_app(self) -> None:
        try:
            await self.page.window.close()
        except Exception:  # noqa: BLE001
            self.page.pop_dialog()
            w.snack(self.page, "Please close the app window to finish the update.")
