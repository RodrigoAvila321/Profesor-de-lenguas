"""In-app updates from the GitHub releases of the project (only when the user presses the button).

Each release publishes an `update.json` manifest:

    {"version": "1.3.0", "runtime": 1, "notes": "...", "notes_es": "...",
     "code_url": ".../profesor-code.zip", "sha256": "...",
     "installers": {"macos": ".../ProfesorDeLenguas-macOS.zip", "windows": ".../ProfesorDeLenguas-Windows.zip"},
     "page": ".../releases/tag/v1.3.0"}

- Same `runtime` as the installed app  -> quick update: download the code zip,
  verify its SHA-256, unpack it next to the user data and load it on next start.
- Different `runtime`                  -> a new installer is required.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import shutil
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

from .. import REQUIRES_RUNTIME, __version__
from ..config import data_dir

REPO = "RodrigoAvila321/Profesor-de-lenguas"
MANIFEST_URL = f"https://github.com/{REPO}/releases/latest/download/update.json"
RELEASES_PAGE = f"https://github.com/{REPO}/releases/latest"
USER_AGENT = "ProfesorDeLenguas-Updater/1.0"


class UpdateError(Exception):
    """A user-presentable error."""


@dataclass
class UpdateInfo:
    status: str  # "up_to_date" | "quick" | "installer"
    current: str
    version: str = ""
    notes: str = ""
    notes_es: str = ""
    code_url: str = ""
    sha256: str = ""
    installers: dict = field(default_factory=dict)
    page: str = RELEASES_PAGE


def version_tuple(v: str) -> tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", v or "0")[:3]) or (0,)


def running_version() -> str:
    return __version__


def running_runtime() -> int:
    try:
        return int(os.environ.get("PROFESOR_RUNTIME", REQUIRES_RUNTIME))
    except ValueError:
        return REQUIRES_RUNTIME


def code_dir() -> Path:
    path = data_dir() / "code"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _get(url: str, timeout: float = 30.0) -> bytes:
    import httpx

    try:
        r = httpx.get(url, timeout=timeout, follow_redirects=True, headers={"User-Agent": USER_AGENT})
    except httpx.HTTPError as e:
        raise UpdateError("Could not reach GitHub. Check your internet connection.") from e
    if r.status_code == 404:
        raise UpdateError("No published version was found yet.")
    if r.status_code >= 400:
        raise UpdateError(f"GitHub returned an error ({r.status_code}). Try again later.")
    return r.content


def evaluate(manifest: dict, current: str, runtime: int) -> UpdateInfo:
    info = UpdateInfo(
        status="up_to_date",
        current=current,
        version=str(manifest.get("version", "")),
        notes=manifest.get("notes", ""),
        notes_es=manifest.get("notes_es", ""),
        code_url=manifest.get("code_url", ""),
        sha256=manifest.get("sha256", ""),
        installers=dict(manifest.get("installers") or {}),
        page=manifest.get("page") or RELEASES_PAGE,
    )
    if not info.version or version_tuple(info.version) <= version_tuple(current):
        return info
    if int(manifest.get("runtime", -1)) == runtime and info.code_url and info.sha256:
        info.status = "quick"
    else:
        info.status = "installer"
    return info


def check() -> UpdateInfo:
    """Blocking. Ask GitHub for the latest published version."""
    try:
        manifest = json.loads(_get(MANIFEST_URL, timeout=20.0))
    except ValueError as e:
        raise UpdateError("The update information is not valid. Try again later.") from e
    return evaluate(manifest, running_version(), running_runtime())


def _safe_extract(zf: zipfile.ZipFile, dest: Path) -> None:
    for member in zf.infolist():
        name = member.filename
        if name.startswith("/") or ".." in Path(name).parts or not name.startswith("profesor/"):
            raise UpdateError("The update package has an unexpected structure.")
    zf.extractall(dest)


def install_code(data: bytes, info: UpdateInfo, runtime: int | None = None) -> Path:
    """Verify and unpack a code package; it becomes active on the next start. Returns its folder."""
    if hashlib.sha256(data).hexdigest().lower() != info.sha256.lower():
        raise UpdateError("The download is incomplete or corrupted (checksum mismatch). Try again.")
    base = code_dir()
    folder = f"v{info.version}"
    staging = base / f".staging-{info.version}"
    shutil.rmtree(staging, ignore_errors=True)
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            _safe_extract(zf, staging)
    except zipfile.BadZipFile as e:
        shutil.rmtree(staging, ignore_errors=True)
        raise UpdateError("The update package is damaged. Try again.") from e
    init = staging / "profesor" / "__init__.py"
    try:
        text = init.read_text(encoding="utf-8")
    except OSError as e:
        shutil.rmtree(staging, ignore_errors=True)
        raise UpdateError("The update package is incomplete.") from e
    m = re.search(r'__version__\s*=\s*["\']([^"\']+)["\']', text)
    if not m or m.group(1) != info.version:
        shutil.rmtree(staging, ignore_errors=True)
        raise UpdateError("The update package does not match the announced version.")
    for py in staging.rglob("*.py"):
        try:
            compile(py.read_text(encoding="utf-8"), str(py), "exec")  # syntax check, writes nothing
        except (SyntaxError, ValueError, UnicodeDecodeError) as e:
            shutil.rmtree(staging, ignore_errors=True)
            raise UpdateError("The update package contains invalid code; it was not installed.") from e
    target = base / folder
    shutil.rmtree(target, ignore_errors=True)
    staging.replace(target)
    state = {
        "version": info.version,
        "runtime": runtime if runtime is not None else running_runtime(),
        "path": folder,
        "status": "pending",
        "attempts": 0,
    }
    tmp = base / "state.tmp"
    tmp.write_text(json.dumps(state, indent=2), encoding="utf-8")
    tmp.replace(base / "state.json")
    _cleanup(base, keep={folder, f"v{running_version()}"})
    return target


def _cleanup(base: Path, keep: set[str]) -> None:
    for child in base.iterdir():
        if child.is_dir() and child.name.startswith("v") and child.name not in keep:
            shutil.rmtree(child, ignore_errors=True)


def download_and_install(info: UpdateInfo) -> Path:
    """Blocking. Download the quick-update package for `info` and install it."""
    if info.status != "quick":
        raise UpdateError("This version requires the full installer.")
    return install_code(_get(info.code_url, timeout=120.0), info)


def mark_started_ok() -> None:
    """Called once the app has started: a pending update is confirmed as working."""
    if not os.environ.get("PROFESOR_CODE_UPDATE"):
        return
    path = code_dir() / "state.json"
    try:
        state = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return
    if state.get("status") == "pending" and state.get("version") == running_version():
        state.update(status="ok", attempts=0)
        path.write_text(json.dumps(state, indent=2), encoding="utf-8")


def update_failed_before() -> str | None:
    """Version of an update that was disabled because it failed to start, if any."""
    try:
        state = json.loads((code_dir() / "state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if state.get("status") == "failed" and version_tuple(state.get("version", "0")) > version_tuple(running_version()):
        return state.get("version")
    return None


def installer_for_platform(info: UpdateInfo, platform: str) -> str:
    key = "macos" if platform in ("darwin", "macos") else ("windows" if platform in ("win32", "windows") else "")
    return info.installers.get(key) or info.page
