"""Appointments from iCal addresses and CalDAV servers, including recurring ones."""
from __future__ import annotations

import sys
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

import icalendar
import recurring_ical_events

from .config import ConfigError, secret
from .fetch import fetch
from .model import Block, Section
from .words import WORDS, long_date

WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


@dataclass(frozen=True)
class Event:
    start: datetime
    end: datetime
    all_day: bool
    title: str
    place: str
    others: bool        # someone else's calendar, shown for coordination only


def parse(data: str | bytes, first: date, days: int, tz, others: bool = False) -> list[Event]:
    begin = datetime.combine(first, time(), tz)
    found = []
    for calendar in icalendar.Calendar.from_ical(data, multiple=True):
        for e in recurring_ical_events.of(calendar).between(begin, begin + timedelta(days=days)):
            if str(e.get("STATUS", "")).upper() == "CANCELLED":
                continue
            start, end = e.start, e.end
            all_day = not isinstance(start, datetime)
            if all_day:
                start, end = datetime.combine(start, time(), tz), datetime.combine(end, time(), tz)
            else:
                start, end = (x.astimezone(tz) if x.tzinfo else x.replace(tzinfo=tz) for x in (start, end))
            found.append(Event(start, end, all_day, " ".join(str(e.get("SUMMARY", "")).split()) or "–",
                               ", ".join(str(e.get("LOCATION", "")).split("\n")).strip(), others))
    return found


def _caldav(source: dict, first: date, days: int, tz) -> list[Event]:
    import caldav

    url = source.get("url") or secret(source["url_env"])
    begin = datetime.combine(first, time(), tz)
    wanted, found, seen = set(source.get("calendars", [])), [], set()
    with caldav.DAVClient(url=url, username=secret(source["user_env"]),
                          password=secret(source["password_env"]), timeout=30) as client:
        for calendar in client.principal().calendars():
            name = calendar.get_display_name() or ""
            seen.add(name)
            if wanted and name not in wanted:
                continue
            for item in calendar.search(start=begin, end=begin + timedelta(days=days), event=True, expand=False):
                found += parse(item.data, first, days, tz, source.get("others", False))
    if wanted - seen:
        raise LookupError(f"no calendar called {', '.join(sorted(wanted - seen))}")
    return found


def collect(c: dict, first: date) -> tuple[list[Event], list[str]]:
    """All appointments, and the names of the calendars that failed."""
    days, events, failed = c["calendar"].get("days", 3), [], []
    for s in c["calendar"]["sources"]:
        try:
            if s["type"] == "caldav":
                events += _caldav(s, first, days, c["tz"])
            else:
                events += parse(fetch(s.get("url") or secret(s["url_env"])), first, days, c["tz"],
                                s.get("others", False))
        except Exception as e:
            # the address can be a secret, so only the kind of error is logged
            print(f"calendar {s['name']}: {e if isinstance(e, (ConfigError, LookupError)) else type(e).__name__}",
                  file=sys.stderr)
            failed.append(s["name"])
    return sorted(set(events), key=lambda e: (not e.all_day, e.start, e.title)), failed


def _on(events: list[Event], day: date, tz) -> list[Event]:
    a = datetime.combine(day, time(), tz)
    b = datetime.combine(day + timedelta(days=1), time(), tz)
    return [e for e in events if e.start < b and (e.end > a or e.start >= a)]


def line(e: Event, day: date, lang: str) -> str:
    w = WORDS[lang]
    starts, ends = e.start.date() == day, e.end.date() == day
    if e.all_day or not (starts or ends):
        when = w["all_day"]
    elif not starts:
        when = f"{w['until']} {e.end:%H:%M}"
    elif ends and e.end > e.start:
        when = f"{e.start:%H:%M}–{e.end:%H:%M}"
    else:
        when = f"{e.start:%H:%M}"
    return f"{when}  {e.title}" + (f" ({e.place})" if e.place else "")


def _day(events: list[Event], day: date, c: dict) -> list[Block]:
    lang, here = c["language"], _on(events, day, c["tz"])
    blocks = [Block(line(e, day, lang), "li") for e in here if not e.others]
    others = [Block(line(e, day, lang), "li") for e in here if e.others]
    return blocks + ([Block(WORDS[lang]["others"], "note"), *others] if others else [])


def today_section(c: dict, today: date, events: list[Event], failed: list[str]) -> Section:
    w = WORDS[c["language"]]
    blocks = _day(events, today, c)
    if not blocks and not failed and c["calendar"]["sources"]:
        blocks = [Block(w["nothing"])]
    blocks += [Block(w["calendar_failed"].format(n), "note") for n in failed]
    t = c["today"]
    blocks += [Block(x, "li") for x in t.get("every_day", []) + t.get(WEEKDAYS[today.weekday()], [])]
    return Section(w["today"], blocks)


def outlook_section(c: dict, today: date, events: list[Event], failed: list[str]) -> Section:
    blocks = []
    for n in range(1, c["calendar"].get("days", 3)):
        day = today + timedelta(days=n)
        if here := _day(events, day, c):
            blocks += [Block(long_date(day, c["language"]), "h"), *here]
    if not blocks and not failed and c["calendar"]["sources"]:
        blocks = [Block(WORDS[c["language"]]["nothing_ahead"])]
    if "today" not in c["sections"]:
        blocks += [Block(WORDS[c["language"]]["calendar_failed"].format(n), "note") for n in failed]
    return Section(WORDS[c["language"]]["outlook"], blocks)
