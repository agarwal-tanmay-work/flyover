"""Change the name, course or skills everywhere, and pack the ZIP again.

    python tools/fill.py --name "A. Name" --about "Course, College" --skills "What you are good at."

Every part is optional. When name, course or skills change, the deck and the idea document are made again.
That needs: pip install -r docs/requirements.txt
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(*parts: str) -> None:
    subprocess.run([sys.executable, *(str(ROOT / parts[0]), *parts[1:])], check=True)


def main() -> None:
    p = argparse.ArgumentParser()
    for name in ("name", "about", "skills", "work"):
        p.add_argument(f"--{name}")
    a = vars(p.parse_args())
    card = ROOT / "docs" / "deck" / "team.json"
    new = {k: a[k] for k in ("name", "about", "skills", "work") if a[k]}
    if new:
        card.write_text(json.dumps({**json.loads(card.read_text(encoding="utf-8")), **new}, ensure_ascii=False, indent=1), encoding="utf-8")
        run("tools/readme.py")
        run("docs/deck/make.py")
        run("docs/idea/make.py")
    run("tools/pack.py")


if __name__ == "__main__":
    main()
