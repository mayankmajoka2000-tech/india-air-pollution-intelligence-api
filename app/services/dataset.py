"""Read the 320k-row development dataset once per process instead of on every request."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import pandas as pd


@lru_cache(maxsize=2)
def _read(path: str, mtime: float) -> pd.DataFrame:
    return pd.read_csv(path)


def read_dataset(path: Path) -> pd.DataFrame:
    """Cached read; returns a copy so callers can add or drop columns safely."""
    return _read(str(path), path.stat().st_mtime).copy()
