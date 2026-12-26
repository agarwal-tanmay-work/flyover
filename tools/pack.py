"""Pack the project into one ZIP for the submission, without caches and work files.

The music and the recorded sounds of the film stay out: they may be used inside a film, not passed on as files.

    python tools/pack.py
"""

from __future__ import annotations

import shutil
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if sys.platform == "win32":
    ROOT = Path("\\\\?\\" + str(ROOT))  # otherwise Windows silently skips files with more than 260 letters in their path
OUT = ROOT.parent / "FLYOVER-project.zip"
SKIP_FOLDERS = {"node_modules", "__pycache__", ".pytest_cache", ".cache", ".gstack", ".venv", ".git", "work", "live", "slides", "sound"}
SKIP_FILES = {"pool.json", "fill.log"}


def wanted(path: Path) -> bool:
    parts = path.relative_to(ROOT).parts
    return path.is_file() and not SKIP_FOLDERS & set(parts) and path.name not in SKIP_FILES


def main() -> None:
    (ROOT / "submission").mkdir(exist_ok=True)
    for name in ("FLYOVER-demo.mp4", "FLYOVER-pitch-deck.pdf", "FLYOVER-pitch-deck.pptx", "FLYOVER-idea.pdf"):
        if (ROOT.parent / name).exists():  # made by the scripts in docs/
            shutil.copy2(ROOT.parent / name, ROOT / "submission" / name)
    files = sorted(p for p in ROOT.rglob("*") if wanted(p))
    placeholders = [f"{p.relative_to(ROOT)}: {word}" for p in files if p.suffix in (".md", ".txt", ".html") for word in ("`VIDEO_LINK`", "`DECK_LINK`", "[Your name]")
                    if word in p.read_text(encoding="utf-8", errors="ignore")]
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as pack:
        for p in files:
            pack.write(p, Path("flyover") / p.relative_to(ROOT))
    print(f"{OUT.name}: {len(files)} files, {OUT.stat().st_size / 1e6:.1f} MB")
    for line in placeholders:
        print("STILL TO FILL IN", line)


if __name__ == "__main__":
    main()
