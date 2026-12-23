"""Reads morgenbrief.toml and .env, and says clearly what is wrong with them."""
from __future__ import annotations

import os
import tomllib
from pathlib import Path
from zoneinfo import ZoneInfo

from .words import WORDS

SECTIONS = ("weather", "today", "outlook", "news", "reading", "music")
KEYS = {
    "": {"language", "timezone", "sections", "data", "weather", "calendar", "today", "news", "reading",
         "music", "claude", "mail"},
    "weather": {"place", "latitude", "longitude"},
    "calendar": {"days", "sources"},
    "calendar.sources": {"name", "type", "url", "url_env", "user_env", "password_env", "calendars", "others"},
    "today": {"every_day", "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"},
    "news": {"name", "url", "count", "language", "summaries"},
    "reading": {"title", "folder", "language", "level", "words", "weekdays", "glosses", "cards", "card_count",
                "deck", "known", "topics"},
    "music": {"library"},
    "claude": {"model", "effort"},
    "mail": {"host", "port", "user_env", "password_env", "sender", "to", "kindle"},
}


class ConfigError(Exception):
    pass


def load_env(path: Path) -> None:
    """KEY=value lines. What is already set in the environment wins."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.removeprefix("export ").split("=", 1)
        value = value.strip()
        if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        os.environ.setdefault(key.strip(), value)


def secret(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise ConfigError(f"{name} is not set (environment or .env)")
    return value


def _check(table: dict, where: str) -> None:
    if not isinstance(table, dict):
        raise ConfigError(f"[{where}] must be a table")
    unknown = set(table) - KEYS[where]
    if unknown:
        raise ConfigError(f"unknown setting {', '.join(sorted(unknown))} in [{where or 'top level'}]")


def _need(table: dict, where: str, *keys: str) -> None:
    for key in keys:
        if key not in table:
            raise ConfigError(f"[{where}] needs {key}")


def load(path: Path) -> dict:
    try:
        c = tomllib.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ConfigError(f"{path} not found; copy morgenbrief.example.toml to start") from None
    except tomllib.TOMLDecodeError as e:
        raise ConfigError(f"{path}: {e}") from None
    _check(c, "")
    for name in ("weather", "calendar", "today", "music", "claude", "mail"):
        _check(c.setdefault(name, {}), name)
    for name, tables in (("news", c.setdefault("news", [])), ("reading", c.setdefault("reading", [])),
                         ("calendar.sources", c["calendar"].setdefault("sources", []))):
        if not isinstance(tables, list):
            raise ConfigError(f"write [[{name}]] with two brackets")
        for t in tables:
            _check(t, name)

    c.setdefault("language", "en")
    if c["language"] not in WORDS:
        raise ConfigError(f"language must be one of {', '.join(WORDS)}")
    try:
        c["tz"] = ZoneInfo(c.setdefault("timezone", "Europe/Berlin"))
    except Exception:
        raise ConfigError(f"unknown timezone {c['timezone']}") from None
    c["base"] = path.resolve().parent
    c["data"] = c["base"] / c.get("data", "data")
    wanted = c.setdefault("sections", [s for s in SECTIONS if s in ("today", "outlook") or c.get(s)])
    for s in wanted:
        if s not in SECTIONS:
            raise ConfigError(f"unknown section {s}; possible: {', '.join(SECTIONS)}")
    if "weather" in wanted:
        _need(c["weather"], "weather", "place", "latitude", "longitude")
    if "music" in wanted:
        _need(c["music"], "music", "library")
    for s in c["calendar"]["sources"]:
        _need(s, "calendar.sources", "name")
        if s.setdefault("type", "ical") not in ("ical", "caldav"):
            raise ConfigError("calendar type must be ical or caldav")
        if not (s.get("url") or s.get("url_env")):
            raise ConfigError(f"calendar {s['name']} needs url or url_env")
        if s["type"] == "caldav":
            _need(s, "calendar.sources", "user_env", "password_env")
    for n in c["news"]:
        _need(n, "news", "name", "url")
    titles = [r.get("title") for r in c["reading"]]
    for r in c["reading"]:
        _need(r, "reading", "title", "language")
        if titles.count(r["title"]) > 1:
            raise ConfigError(f"two [[reading]] entries are called {r['title']}")
        if bool(r.get("folder")) == bool(r.get("topics")):
            raise ConfigError(f"reading {r['title']} needs either folder or topics")
        if r.setdefault("cards", "") not in ("", "words", "knowledge"):
            raise ConfigError('cards must be "words", "knowledge" or left out')
        r.setdefault("glosses", r["cards"] == "words" or bool(r.get("topics")))
        if r["cards"] == "words" and not r["glosses"]:
            raise ConfigError(f'reading {r["title"]}: cards = "words" needs glosses')
        words = r.setdefault("words", [180, 280])
        if not (isinstance(words, list) and len(words) == 2 and 0 < words[0] <= words[1]):
            raise ConfigError(f"reading {r['title']}: words must be [least, most]")
    c["claude"].setdefault("model", "claude-sonnet-5-6")
    c["claude"].setdefault("effort", "low")
    return c
