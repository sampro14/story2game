"""Where the art scripts find their CC0 inputs and write their renders."""

import os
from pathlib import Path

CACHE = Path(os.environ.get("S2G_ART_CACHE", Path(__file__).parent / ".cache"))
MH = f"{CACHE}/makehuman/makehuman/data"
MP = f"{CACHE}/mpfb2/src/mpfb/data"
HDRI = f"{CACHE}/hdri"
MODELS = f"{CACHE}/models"
OUT = f"{CACHE}/out"
