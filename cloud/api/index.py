"""The live checks on Vercel: the same server as on a laptop, without its website (that comes from public/)."""

import ctypes
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
expat = ROOT / "lib" / "libexpat.so.1"  # put there by build.sh
if expat.exists():
    ctypes.CDLL(str(expat), mode=ctypes.RTLD_GLOBAL)

from flyover.server import app  # noqa: E402, F401
