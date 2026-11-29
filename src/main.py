"""Bootstrap of Profesor de Lenguas.

This file ships inside the installer and is never replaced by in-app updates.
In-app ("quick") updates only replace the `profesor` package: they are
downloaded to <data dir>/code/<version>/profesor and loaded from there when
they target the same RUNTIME_VERSION as this installer. If an update fails to
start twice, it is disabled and the version bundled with the installer is used.

Bump RUNTIME_VERSION whenever a release changes anything that a code update
cannot deliver (this file, dependencies, Flet version, permissions, icons):
the app will then offer the full installer instead of a quick update.
"""

import json
import os
import re
import sys
from pathlib import Path

RUNTIME_VERSION = 1
MAX_START_ATTEMPTS = 2

def use_system_certificates() -> bool:
    """Verify HTTPS with the operating system's certificate store (macOS Keychain / Windows).

    Python from python.org on macOS ships without root certificates, and corporate
    networks often inspect TLS with their own root CA. Both make downloads fail with
    CERTIFICATE_VERIFY_FAILED (including the first-run download of the Flet window).
    truststore makes Python trust exactly what the operating system trusts.
    """
    if sys.platform not in ("darwin", "win32"):
        return False
    try:
        import truststore

        truststore.inject_into_ssl()
        return True
    except Exception:  # noqa: BLE001 - fall back to Python's default certificates
        return False


def app_data_dir() -> Path:
    base = os.environ.get("FLET_APP_STORAGE_DATA")
    return Path(base) if base else Path.home() / ".profesor-de-lenguas"


def version_tuple(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", v or "0")[:3]) or (0,)


def _purge_profesor_modules() -> None:
    for name in list(sys.modules):
        if name == "profesor" or name.startswith("profesor."):
            del sys.modules[name]


def bundled_version() -> str:
    """Version of the `profesor` package shipped with this installer (works with .py or compiled .pyc)."""
    try:
        import profesor

        return str(getattr(profesor, "__version__", "0"))
    except Exception:  # noqa: BLE001
        return "0"
    finally:
        _purge_profesor_modules()


def _state_path(data_dir: Path) -> Path:
    return data_dir / "code" / "state.json"


def _write_state(data_dir: Path, state: dict) -> None:
    try:
        path = _state_path(data_dir)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
        tmp.replace(path)
    except OSError:
        pass


def activate_code_update(data_dir: Path | None = None) -> dict | None:
    """Put a downloaded code update first on sys.path if it is valid for this installer."""
    data_dir = data_dir or app_data_dir()
    try:
        state = json.loads(_state_path(data_dir).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if state.get("status") == "failed" or int(state.get("runtime", -1)) != RUNTIME_VERSION:
        return None
    if version_tuple(state.get("version", "0")) <= version_tuple(bundled_version()):
        return None  # the installed app is already as new (e.g. after a full reinstall)
    root = data_dir / "code" / str(state.get("path", ""))
    if not (root / "profesor" / "__init__.py").is_file():
        return None
    if state.get("status") == "pending":
        state["attempts"] = int(state.get("attempts", 0)) + 1
        if state["attempts"] > MAX_START_ATTEMPTS:
            state["status"] = "failed"
            _write_state(data_dir, state)
            return None
        _write_state(data_dir, state)
    sys.path.insert(0, str(root))
    os.environ["PROFESOR_CODE_UPDATE"] = state.get("version", "")
    return state


def deactivate_code_update(state: dict, data_dir: Path | None = None) -> None:
    """Undo activate_code_update and mark the update as failed."""
    data_dir = data_dir or app_data_dir()
    root = str(data_dir / "code" / str(state.get("path", "")))
    while root in sys.path:
        sys.path.remove(root)
    _purge_profesor_modules()
    os.environ.pop("PROFESOR_CODE_UPDATE", None)
    state["status"] = "failed"
    _write_state(data_dir, state)


def load_app():
    """Import the app (update first, bundled version as fallback). Returns the `main(page)` callable."""
    os.environ["PROFESOR_RUNTIME"] = str(RUNTIME_VERSION)
    state = activate_code_update()
    try:
        from profesor.ui.app import main as app_main
    except Exception:  # noqa: BLE001 - a broken update must never brick the app
        if not state:
            raise
        deactivate_code_update(state)
        state = None
        from profesor.ui.app import main as app_main
    if not state:
        return app_main

    def guarded_main(page):
        try:
            return app_main(page)
        except Exception:
            deactivate_code_update(state)
            raise

    return guarded_main


use_system_certificates()

if __name__ == "__main__":
    import flet as ft

    ft.run(load_app())
