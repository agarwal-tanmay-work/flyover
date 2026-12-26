"""Put the website and the live checks online with Vercel (needs the Vercel command line, logged in).

    python tools/deploy.py            collect the files in a temporary folder and deploy them
    python tools/deploy.py --folder   only collect the files

The website is a folder of plain files. The live check is one Python function in Frankfurt, close to
the European data centre that stores the satellite photos.
"""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(tempfile.gettempdir()) / "flyover-cloud"  # a short path, because Windows refuses very long ones
NAME = "flyover-india"


def long(path: Path) -> Path:
    """Windows opens paths with more than 260 letters only when they are written like this."""
    return Path("\\\\?\\" + str(path)) if sys.platform == "win32" else path


def build(site: bool = True) -> None:
    OUT.mkdir(exist_ok=True)
    for old in OUT.iterdir():
        if old.name != ".vercel":  # it remembers which project this is
            shutil.rmtree(old) if old.is_dir() else old.unlink()
    shutil.copytree(long(ROOT / "cloud"), OUT, dirs_exist_ok=True)
    shutil.copytree(long(ROOT / "flyover"), OUT / "flyover", ignore=shutil.ignore_patterns("static", "__pycache__"))
    (OUT / "data").mkdir()
    for name in ("highways.json", "places.json"):
        shutil.copy2(ROOT / "data" / name, OUT / "data" / name)
    (OUT / ".python-version").write_text("3.13\n", encoding="utf-8")
    if site:
        shutil.copytree(long(ROOT / "flyover" / "static"), OUT / "public", ignore=shutil.ignore_patterns("vercel.json"))
    else:
        (OUT / "public").mkdir()
        (OUT / "public" / "index.html").write_text("FLYOVER is being set up.", encoding="utf-8")


def vercel(*words: str) -> int:
    return subprocess.call([shutil.which("vercel") or "vercel", *words], cwd=OUT)


if __name__ == "__main__":
    build("--api" not in sys.argv)
    if "--folder" not in sys.argv:
        if not (OUT / ".vercel" / "project.json").exists():
            vercel("link", "--yes", "--project", NAME)
        raise SystemExit(vercel("deploy", "--prod", "--yes"))
