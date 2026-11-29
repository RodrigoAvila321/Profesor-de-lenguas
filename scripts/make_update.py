"""Build the quick-update package and manifest for a GitHub release.

Usage (CI, on a tag such as v1.3.0):
    python scripts/make_update.py --tag v1.3.0 --out dist

Produces dist/profesor-code.zip (the `profesor` package) and dist/update.json.
The tag must match profesor.__version__; release notes come from release-notes.json.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
REPO = "RodrigoAvila321/Profesor-de-lenguas"


def read_version() -> str:
    text = (SRC / "profesor" / "__init__.py").read_text(encoding="utf-8")
    return re.search(r'__version__\s*=\s*["\']([^"\']+)["\']', text).group(1)


def read_runtime() -> int:
    text = (SRC / "main.py").read_text(encoding="utf-8")
    return int(re.search(r"^RUNTIME_VERSION\s*=\s*(\d+)", text, re.M).group(1))


def build_zip(dest: Path) -> bytes:
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as zf:
        for path in sorted((SRC / "profesor").rglob("*")):
            if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
                zf.write(path, path.relative_to(SRC).as_posix())
    return dest.read_bytes()


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag")
    ap.add_argument("--print-version", action="store_true", help="print profesor.__version__ and exit")
    ap.add_argument("--out", default="dist")
    ap.add_argument("--repo", default=REPO)
    args = ap.parse_args(argv)

    version = read_version()
    if args.print_version:
        print(version)
        return 0
    if not args.tag:
        ap.error("--tag is required")
    if args.tag.lstrip("v") != version:
        print(f"Tag {args.tag} does not match profesor.__version__ {version}", file=sys.stderr)
        return 1
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    data = build_zip(out / "profesor-code.zip")
    notes = json.loads((ROOT / "release-notes.json").read_text(encoding="utf-8")).get(version, {})
    base = f"https://github.com/{args.repo}/releases/download/{args.tag}"
    manifest = {
        "version": version,
        "runtime": read_runtime(),
        "notes": notes.get("en", ""),
        "notes_es": notes.get("es", ""),
        "code_url": f"{base}/profesor-code.zip",
        "sha256": hashlib.sha256(data).hexdigest(),
        "installers": {
            "macos": f"{base}/ProfesorDeLenguas-macOS.zip",
            "windows": f"{base}/ProfesorDeLenguas-Windows.zip",
        },
        "page": f"https://github.com/{args.repo}/releases/tag/{args.tag}",
    }
    (out / "update.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    body = f"## Profesor de Lenguas {version}\n\n{notes.get('es', '')}\n\n---\n\n{notes.get('en', '')}\n"
    (out / "release-body.md").write_text(body, encoding="utf-8")
    print(json.dumps(manifest, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
