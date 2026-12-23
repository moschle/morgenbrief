"""One line of weather from Open-Meteo (free, no key)."""
from __future__ import annotations

import json
from datetime import date
from urllib.parse import urlencode

from .fetch import fetch
from .model import Block, Section
from .words import WORDS

PARTS = ((0, 6), (6, 10), (10, 13), (13, 18), (18, 24))


def describe(data: dict, place: str, lang: str) -> str:
    w = WORDS[lang]
    d, h = data["daily"], data["hourly"]
    low, high = round(d["temperature_2m_min"][0]), round(d["temperature_2m_max"][0])
    sky = w["sky"].get(d["weather_code"][0], "")
    line = f"{place}: " + (f"{sky}, " if sky else "") + f"{low} {w['until'] if lang == 'de' else 'to'} {high} °C"
    wet = []
    for name, (a, b) in zip(w["parts"], PARTS):
        amount = sum(x or 0 for x in h["precipitation"][a:b])
        if amount >= 0.2:
            number = f"{amount:.1f}".replace(".", "," if lang == "de" else ".")
            wet.append(f"{name} {w['rain'].format(number)}")
    return line + (". " + "; ".join([wet[0][0].upper() + wet[0][1:], *wet[1:]]) if wet else "") + "."


def section(c: dict, today: date) -> Section:
    p = c["weather"]
    data = json.loads(fetch("https://api.open-meteo.com/v1/forecast?" + urlencode({
        "latitude": p["latitude"], "longitude": p["longitude"], "timezone": c["timezone"],
        "start_date": today.isoformat(), "end_date": today.isoformat(),
        "daily": "temperature_2m_max,temperature_2m_min,weather_code", "hourly": "precipitation"})))
    return Section(WORDS[c["language"]]["weather"], [Block(describe(data, p["place"], c["language"]))])
