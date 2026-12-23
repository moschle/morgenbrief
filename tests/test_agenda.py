import os
import socket
import subprocess
import sys
import time
import urllib.request
from datetime import date
from zoneinfo import ZoneInfo

import pytest

from morgenbrief import agenda

TZ = ZoneInfo("Europe/Berlin")
WED = date(2026, 12, 23)


def ics(*events):
    return "\r\n".join(["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:t",
                        *(f"BEGIN:VEVENT\r\nUID:{n}\r\nDTSTAMP:20260101T000000Z\r\n{e}\r\nEND:VEVENT"
                          for n, e in enumerate(events)), "END:VCALENDAR", ""])


def config(**k):
    return {"language": "de", "tz": TZ, "sections": ["today", "outlook"], "today": {},
            "calendar": {"days": 3, "sources": [{"name": "A", "type": "ical", "url": "x"}]}, **k}


def lines(events, day):
    return [agenda.line(e, day, "de") for e in agenda._on(events, day, TZ)]


def test_times_zones_and_recurrence():
    events = agenda.parse(ics(
        "DTSTART:20261223T080000Z\r\nDTEND:20261223T090000Z\r\nSUMMARY:Zahnarzt\\, Kontrolle\r\nLOCATION:Halle\\, Markt 1",
        "DTSTART;TZID=Europe/Berlin:20260107T190000\r\nDTEND;TZID=Europe/Berlin:20260107T210000\r\n"
        "RRULE:FREQ=WEEKLY\r\nEXDATE;TZID=Europe/Berlin:20261230T190000\r\nSUMMARY:Chor",
        "DTSTART:20261223T120000Z\r\nDTEND:20261223T130000Z\r\nSTATUS:CANCELLED\r\nSUMMARY:Abgesagt"), WED, 3, TZ)
    assert lines(events, WED) == ["09:00–10:00  Zahnarzt, Kontrolle (Halle, Markt 1)", "19:00–21:00  Chor"]


def test_several_days_and_midnight():
    events = agenda.parse(ics(
        "DTSTART;VALUE=DATE:20261221\r\nDTEND;VALUE=DATE:20261225\r\nSUMMARY:Reise",
        "DTSTART:20261223T210000Z\r\nDTEND:20261224T010000Z\r\nSUMMARY:Nachtzug"), WED, 3, TZ)
    assert lines(events, WED) == ["ganztägig  Reise", "22:00  Nachtzug"]
    assert lines(events, date(2026, 12, 24)) == ["ganztägig  Reise", "bis 02:00  Nachtzug"]
    assert lines(events, date(2026, 12, 25)) == []


def test_a_failing_calendar_is_never_silent(web):
    web.pages["/good"] = ics("DTSTART;VALUE=DATE:20261224\r\nSUMMARY:Heiligabend").encode()
    c = config(calendar={"days": 3, "sources": [
        {"name": "Gut", "type": "ical", "url": web.url + "/good", "others": True},
        {"name": "Weg", "type": "ical", "url": web.url + "/gone"}]})
    events, failed = agenda.collect(c, WED)
    assert failed == ["Weg"]
    assert "Weg" in agenda.today_section(c, WED, events, failed).blocks[0].text
    ahead = agenda.outlook_section(c, WED, events, failed).blocks
    assert [b.text for b in ahead] == ["Donnerstag, 24. Dezember", "Zur Abstimmung", "ganztägig  Heiligabend"]


def test_caldav(tmp_path, monkeypatch):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env = {k: v for k, v in os.environ.items() if "proxy" not in k.lower()}
    server = subprocess.Popen(
        [sys.executable, "-m", "radicale", "--hosts", f"127.0.0.1:{port}", "--auth-type", "none",
         "--storage-filesystem-folder", str(tmp_path)], env=env, stderr=subprocess.DEVNULL)
    try:
        import caldav
        for k in [k for k in os.environ if k.lower().endswith("_proxy") and k.lower() != "no_proxy"]:
            monkeypatch.delenv(k)
        url = f"http://127.0.0.1:{port}/"
        for _ in range(100):
            try:
                urllib.request.urlopen(url, timeout=1)
                break
            except OSError:
                time.sleep(0.1)
        monkeypatch.setenv("U", "me")
        monkeypatch.setenv("P", "secret")
        principal = caldav.DAVClient(url=url, username="me", password="secret").principal()
        for name in ("Mine", "Not mine"):
            principal.make_calendar(name=name).save_event(ics(
                f"DTSTART;TZID=Europe/Berlin:20261201T100000\r\nRRULE:FREQ=DAILY\r\nSUMMARY:{name}"))
        source = {"name": "D", "type": "caldav", "url": url, "user_env": "U", "password_env": "P",
                  "calendars": ["Mine"]}
        assert [e.title for e in agenda._caldav(source, WED, 1, TZ)] == ["Mine"]
        with pytest.raises(LookupError):
            agenda._caldav({**source, "calendars": ["Typo"]}, WED, 1, TZ)
    finally:
        server.terminate()
        server.wait()
