"""Mark where buildings stand beside each road (needs internet once; the result is stored)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from flyover import store  # noqa: E402
from flyover.places import DATA, load  # noqa: E402
from flyover.settlement import houses_beside  # noqa: E402

if __name__ == "__main__":
    out = DATA / "houses"
    out.mkdir(exist_ok=True)
    for place in load():
        path = out / f"{place.id}.npz"
        if path.exists() or not (store.PROFILES / f"{place.id}.npz").exists():
            continue
        try:
            _, _, lines = store.load_parts(place.id)
            sides = {f"side{i}": houses_beside(line).astype("float16") for i, line in enumerate(lines)}
            np.savez_compressed(path, **sides)
            print(place.id, [f"{(s > 0.25).mean():.0%} between houses" for s in sides.values()], flush=True)
        except Exception as error:
            print(place.id, "failed:", type(error).__name__, str(error)[:120], flush=True)
