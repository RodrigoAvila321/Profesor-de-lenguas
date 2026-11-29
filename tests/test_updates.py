"""In-app updates: manifest evaluation, verified install, bootstrap activation and rollback."""

import hashlib
import io
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from profesor import REQUIRES_RUNTIME, __version__
from profesor.services import updater

ROOT = Path(__file__).resolve().parents[1]


def make_package(version: str, extra: dict | None = None) -> bytes:
    """A minimal `profesor` package zip whose UI prints its version when started."""
    files = {
        "profesor/__init__.py": f'__version__ = "{version}"\nREQUIRES_RUNTIME = 1\n',
        "profesor/ui/__init__.py": "",
        "profesor/ui/app.py": "import profesor\n\ndef main(page):\n    return 'started ' + profesor.__version__\n",
    }
    files.update(extra or {})
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, text in files.items():
            zf.writestr(name, text)
    return buf.getvalue()


def info_for(data: bytes, version: str) -> updater.UpdateInfo:
    return updater.UpdateInfo(status="quick", current=__version__, version=version, code_url="x", sha256=hashlib.sha256(data).hexdigest())


@pytest.fixture
def datadir(tmp_path, monkeypatch):
    monkeypatch.setattr(updater, "data_dir", lambda: tmp_path)
    return tmp_path


# ------------------------------------------------------------------ manifest
def test_evaluate_statuses():
    m = {"version": "9.0.0", "runtime": 1, "code_url": "u", "sha256": "s"}
    assert updater.evaluate(m, "1.2.0", 1).status == "quick"
    assert updater.evaluate(m, "1.2.0", 2).status == "installer"
    assert updater.evaluate({**m, "version": "1.2.0"}, "1.2.0", 1).status == "up_to_date"
    assert updater.evaluate({**m, "version": "1.10.0"}, "1.9.3", 1).status == "quick"  # numeric, not text, comparison
    assert updater.evaluate({**m, "sha256": ""}, "1.2.0", 1).status == "installer"


def test_check_reads_latest_manifest(monkeypatch):
    seen = []

    def fake_get(url, timeout=30.0):
        seen.append(url)
        return json.dumps({"version": "99.0.0", "runtime": REQUIRES_RUNTIME, "code_url": "u", "sha256": "s", "notes": "New"}).encode()

    monkeypatch.setattr(updater, "_get", fake_get)
    info = updater.check()
    assert seen == [updater.MANIFEST_URL] and "releases/latest/download/update.json" in seen[0]
    assert info.status == "quick" and info.notes == "New"


def test_installer_link_per_platform():
    info = updater.UpdateInfo(status="installer", current="1", installers={"macos": "mac.zip", "windows": "win.zip"})
    assert updater.installer_for_platform(info, "darwin") == "mac.zip"
    assert updater.installer_for_platform(info, "win32") == "win.zip"
    assert updater.installer_for_platform(info, "linux") == info.page


# ------------------------------------------------------------------ install
def test_install_code_verifies_and_writes_state(datadir):
    data = make_package("9.9.9")
    target = updater.install_code(data, info_for(data, "9.9.9"), runtime=1)
    assert (target / "profesor" / "__init__.py").is_file()
    state = json.loads((datadir / "code" / "state.json").read_text())
    assert state == {"version": "9.9.9", "runtime": 1, "path": "v9.9.9", "status": "pending", "attempts": 0}


@pytest.mark.parametrize(
    "data_fn, message",
    [
        (lambda: make_package("9.9.9"), "checksum"),  # wrong hash (set below)
        (lambda: make_package("9.9.8"), "does not match"),
        (lambda: make_package("9.9.9", {"profesor/bad.py": "def (:\n"}), "invalid code"),
        (lambda: make_package("9.9.9", {"../evil.py": "x = 1"}), "unexpected structure"),
        (lambda: b"not a zip", "damaged"),
    ],
)
def test_install_code_rejects_bad_packages(datadir, data_fn, message):
    data = data_fn()
    info = info_for(data, "9.9.9")
    if message == "checksum":
        info.sha256 = "0" * 64
    with pytest.raises(updater.UpdateError, match=message):
        updater.install_code(data, info, runtime=1)
    assert not (datadir / "code" / "state.json").exists()


def test_download_requires_quick_status(datadir):
    with pytest.raises(updater.UpdateError):
        updater.download_and_install(updater.UpdateInfo(status="installer", current="1"))


# ------------------------------------------------------------------ bootstrap (real subprocess)
def run_bootstrap(datadir: Path) -> subprocess.CompletedProcess:
    code = (
        "import sys; sys.argv=['x']; import runpy\n"
        f"m = runpy.run_path({str(ROOT / 'src' / 'main.py')!r}, run_name='bootstrap')\n"
        "app_main = m['load_app']()\n"
        "import profesor; print('VERSION', profesor.__version__)\n"
    )
    env = {**os.environ, "FLET_APP_STORAGE_DATA": str(datadir), "PYTHONPATH": str(ROOT / "src")}
    return subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, timeout=60)


def test_bootstrap_loads_installed_update(datadir):
    data = make_package("9.9.9")
    updater.install_code(data, info_for(data, "9.9.9"), runtime=1)
    out = run_bootstrap(datadir)
    assert out.returncode == 0, out.stderr
    assert "VERSION 9.9.9" in out.stdout
    assert json.loads((datadir / "code" / "state.json").read_text())["attempts"] == 1


def test_bootstrap_falls_back_when_update_is_broken(datadir):
    data = make_package("9.9.9", {"profesor/ui/app.py": "raise RuntimeError('boom')\n"})
    updater.install_code(data, info_for(data, "9.9.9"), runtime=1)
    out = run_bootstrap(datadir)
    assert out.returncode == 0, out.stderr
    assert f"VERSION {__version__}" in out.stdout  # the bundled app was loaded instead
    assert json.loads((datadir / "code" / "state.json").read_text())["status"] == "failed"


def test_bootstrap_ignores_update_for_other_runtime_or_older_version(datadir):
    data = make_package("9.9.9")
    updater.install_code(data, info_for(data, "9.9.9"), runtime=2)
    assert "9.9.9" not in run_bootstrap(datadir).stdout
    old = make_package("0.0.1")
    updater.install_code(old, info_for(old, "0.0.1"), runtime=1)
    assert "0.0.1" not in run_bootstrap(datadir).stdout


def test_bootstrap_gives_up_after_repeated_failed_starts(datadir):
    data = make_package("9.9.9")
    updater.install_code(data, info_for(data, "9.9.9"), runtime=1)
    state_path = datadir / "code" / "state.json"
    state = json.loads(state_path.read_text())
    state["attempts"] = 2  # two previous starts never confirmed
    state_path.write_text(json.dumps(state))
    assert "9.9.9" not in run_bootstrap(datadir).stdout
    assert json.loads(state_path.read_text())["status"] == "failed"


def test_mark_started_ok(datadir, monkeypatch):
    data = make_package(__version__ + ".1")
    info = info_for(data, __version__ + ".1")
    # Simulate that this version is the one running
    monkeypatch.setattr(updater, "running_version", lambda: info.version)
    monkeypatch.setenv("PROFESOR_CODE_UPDATE", info.version)
    updater.install_code(make_package(info.version), info_for(make_package(info.version), info.version), runtime=1)
    updater.mark_started_ok()
    assert json.loads((datadir / "code" / "state.json").read_text())["status"] == "ok"


# ------------------------------------------------------------------ release packaging
def test_make_update_builds_manifest_matching_package(tmp_path):
    out = subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "make_update.py"), "--tag", f"v{__version__}", "--out", str(tmp_path)],
        capture_output=True, text=True, timeout=60,
    )
    assert out.returncode == 0, out.stderr
    manifest = json.loads((tmp_path / "update.json").read_text())
    data = (tmp_path / "profesor-code.zip").read_bytes()
    assert manifest["version"] == __version__ and manifest["runtime"] == REQUIRES_RUNTIME
    assert manifest["sha256"] == hashlib.sha256(data).hexdigest()
    assert manifest["notes"] and manifest["notes_es"]
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        names = zf.namelist()
    assert "profesor/__init__.py" in names and "profesor/content/word_frequency.txt" in names
    assert all(n.startswith("profesor/") and "__pycache__" not in n for n in names)


def test_make_update_rejects_tag_mismatch(tmp_path):
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "make_update.py"), "--tag", "v0.0.0", "--out", str(tmp_path)], capture_output=True, text=True)
    assert out.returncode == 1
