"""What the letter remembers from one day to the next: data/state.json.

It is written once, after the letter has been sent. If anything fails before that,
the next run starts from the same place.
"""
from __future__ import annotations

import json
import os
from pathlib import Path


def load(folder: Path) -> dict:
    path = folder / "state.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))     # a damaged file should stop the run


def save(folder: Path, state: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    temp = folder / "state.json.tmp"
    temp.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(temp, folder / "state.json")
