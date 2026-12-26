"""Keep what was measured, small enough to ship, so every number can be recomputed offline."""

from __future__ import annotations

from pathlib import Path

import numpy as np

from .catalog import Scene
from .measure import Stretch, from_profiles
from .places import DATA
from .roads import Line

PROFILES = DATA / "profiles"


def squeeze(light: np.ndarray) -> np.ndarray:
    """Half the file size, nothing lost: keep how the slope changes from point to point, low and high bytes apart."""
    bend = light.astype("uint16")
    for _ in range(2):
        bend = np.diff(bend, axis=-1, prepend=np.zeros_like(bend[..., :1]))  # wraps around, which is fine
    signed = bend.view("int16")
    folded = ((signed << 1) ^ (signed >> 15)).view("uint16")  # small numbers of either sign become small
    return np.stack([(folded & 255).astype("uint8"), (folded >> 8).astype("uint8")])


def unsqueeze(planes: np.ndarray) -> np.ndarray:
    folded = planes[0].astype("uint16") | (planes[1].astype("uint16") << 8)
    bend = (folded >> 1) ^ (0 - (folded & 1)).astype("uint16")
    for _ in range(2):
        bend = np.cumsum(bend, axis=-1, dtype="uint16")
    return bend


def light_of(raw, side: int) -> np.ndarray:
    """The brightness along one carriageway: colour x day x point."""
    return unsqueeze(raw[f"bend{side}"]).astype("float32")


def save(place_id: str, stretch: Stretch, folder: Path = PROFILES) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    parts = {}
    for side, (line, profile) in enumerate(zip(stretch.lines, stretch.profiles)):
        parts[f"bend{side}"] = squeeze(np.clip(np.round(profile), 0, 65535))
        parts[f"line{side}"] = np.stack([line.x, line.y]).round(1)
        parts[f"way{side}"] = np.stack([line.tx, line.ty]).astype("float32")
    path = folder / f"{place_id}.npz"
    np.savez_compressed(
        path,
        **parts,
        sides=len(stretch.lines),
        epsg=stretch.lines[0].epsg,
        ids=[s.id for s in stretch.scenes],
        times=[s.time for s in stretch.scenes],
        orbits=[s.orbit for s in stretch.scenes],
        tile=stretch.scenes[0].tile,
    )
    return path


def load_parts(place_id: str, folder: Path = PROFILES) -> tuple[list[np.ndarray], list[Scene], list[Line]]:
    from .constants import STEP

    with np.load(folder / f"{place_id}.npz") as raw:
        tile = str(raw["tile"])
        scenes = [
            Scene(str(i), str(t), tile, int(o), 0.0, (0, 0, 0, 0), {})
            for i, t, o in zip(raw["ids"], raw["times"], raw["orbits"])
        ]
        lines, profiles = [], []
        for side in range(int(raw["sides"])):
            x, y = raw[f"line{side}"]
            tx, ty = raw[f"way{side}"]
            lines.append(Line(np.arange(len(x)) * STEP, x, y, tx, ty, int(raw["epsg"])))
            profiles.append(light_of(raw, side))
    return profiles, scenes, lines


def load(place_id: str, folder: Path = PROFILES) -> Stretch:
    """Measure again from the stored brightness lines. No internet needed."""
    profiles, scenes, lines = load_parts(place_id, folder)
    return from_profiles(profiles, scenes, lines)
