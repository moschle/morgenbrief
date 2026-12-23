"""One album a day from your own library, preferring what you have not heard for long.

Reads the text file that Music and iTunes write (File > Library > Export Playlist) or any CSV
with columns for artist and album. Nothing here is invented by a language model.
"""
from __future__ import annotations

import csv
import io
import random
import re
from datetime import date
from pathlib import Path

from .model import Block, Section
from .words import WORDS

COLUMNS = {
    "artist": ("album artist", "albuminterpret", "artist", "interpret", "künstler"),
    "album": ("album",),
    "plays": ("plays", "play count", "wiedergaben", "zähler"),
    "last": ("last played", "zuletzt gespielt", "zuletzt wiedergegeben"),
}


def _date(s: str) -> date | None:
    if m := re.match(r"(\d{4})-(\d\d?)-(\d\d?)", s):
        y, mo, d = map(int, m.groups())
    elif m := re.match(r"(\d\d?)\.(\d\d?)\.(\d{2,4})", s):
        d, mo, y = map(int, m.groups())
    elif m := re.match(r"(\d\d?)/(\d\d?)/(\d{2,4})", s):
        mo, d, y = map(int, m.groups())
    else:
        return None
    try:
        return date(y + 2000 if y < 100 else y, mo, d)
    except ValueError:
        return None


def albums(path: Path) -> list[dict]:
    raw = path.read_bytes()
    text = raw.decode("utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    head = text.split("\n", 1)[0]
    rows = csv.DictReader(io.StringIO(text), delimiter=max("\t;,", key=head.count))
    names = {(n or "").strip().lower(): n for n in rows.fieldnames or []}
    columns = {k: [names[x] for x in v if x in names] for k, v in COLUMNS.items()}
    if not columns["artist"] or not columns["album"]:
        raise ValueError("the library needs columns for artist and album")

    def value(row: dict, key: str) -> str:
        return next((row[n].strip() for n in columns[key] if row.get(n)), "")

    found: dict = {}
    for row in rows:
        artist, album = value(row, "artist"), value(row, "album")
        if not artist or not album:
            continue
        a = found.setdefault((artist, album), {"artist": artist, "album": album, "plays": 0, "last": None})
        plays = value(row, "plays")
        a["plays"] += int(plays) if plays.isdigit() else 0
        last = _date(value(row, "last"))
        if last and (a["last"] is None or last > a["last"]):
            a["last"] = last
    return list(found.values())


def section(c: dict, today: date) -> Section:
    w = WORDS[c["language"]]
    library = albums(c["base"] / c["music"]["library"])
    if not library:
        raise ValueError("the library is empty")

    def age(a: dict) -> int:
        return (today - a["last"]).days if a["last"] else 365

    weights = [(max(age(a), 0) + 1) / (a["plays"] + 1) for a in library]
    pick = random.Random(today.toordinal()).choices(library, weights)[0]     # same day, same album
    note = ""
    if pick["last"] and age(pick) > 90:
        note = f" ({w['long_ago']})"
    elif not pick["plays"] and not pick["last"] and any(a["plays"] for a in library):
        note = f" ({w['never_played']})"
    return Section(w["music"], [Block(f"{pick['artist']}: {pick['album']}{note}")])
