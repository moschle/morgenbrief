"""morgenbrief: write today's letter and send it."""
from __future__ import annotations

import argparse
import copy
import sys
import tempfile
from datetime import date, datetime
from pathlib import Path

from . import __version__, agenda, music, news, post, reading, render, state, weather
from .config import ConfigError, load, load_env
from .model import Block, Section
from .words import WORDS, long_date


def write(c: dict, today: date, memory: dict, out: Path) -> tuple[list[Section], list[Path]]:
    """All sections in the order of the config. One that fails says so and leaves the others alone."""
    w, sections, packages, events = WORDS[c["language"]], [], [], None
    for name in c["sections"]:
        try:
            if name in ("today", "outlook"):
                events = events or agenda.collect(c, today)
                make = agenda.today_section if name == "today" else agenda.outlook_section
                sections.append(make(c, today, *events))
            elif name == "weather":
                sections.append(weather.section(c, today))
            elif name == "news":
                sections.append(news.section(c))
            elif name == "music":
                sections.append(music.section(c, today))
        except Exception as e:
            print(f"{name}: {type(e).__name__}: {e}", file=sys.stderr)
            sections.append(Section(w[name], [Block(w["failed"].format(w[name]), "note")]))
        if name != "reading":
            continue
        for r in c["reading"]:
            before = copy.deepcopy(memory)
            try:
                s, p = reading.section(r, c, today, memory, out)
                if s:
                    sections.append(s)
                packages += p
            except Exception as e:
                print(f"{r['title']}: {type(e).__name__}: {e}", file=sys.stderr)
                memory.clear()
                memory.update(before)
                sections.append(Section(r["title"], [Block(w["failed"].format(r["title"]), "note")]))
    reading.tidy(memory, today)
    return [s for s in sections if s.blocks], packages


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="morgenbrief", description="Write today's letter and send it.")
    p.add_argument("-c", "--config", type=Path, default=Path("morgenbrief.toml"))
    p.add_argument("--preview", type=Path, metavar="FOLDER",
                   help="write the letter into this folder; send nothing, remember nothing")
    p.add_argument("--date", type=date.fromisoformat, help="another day, YYYY-MM-DD (with --preview)")
    p.add_argument("--version", action="version", version=__version__)
    a = p.parse_args(argv)
    if a.date and not a.preview:
        p.error("--date only works with --preview")
    try:
        load_env(a.config.resolve().parent / ".env")
        c = load(a.config)
        mail = None if a.preview else post.settings(c)
        memory = state.load(c["data"])
    except (ConfigError, ValueError) as e:
        print(f"morgenbrief: {e}", file=sys.stderr)
        return 2
    today, lang = a.date or datetime.now(c["tz"]).date(), c["language"]

    with tempfile.TemporaryDirectory() as temp:
        out = a.preview or Path(temp)
        out.mkdir(parents=True, exist_ok=True)
        sections, packages = write(c, today, memory, out)
        text, html = render.text(sections, today, lang), render.page(sections, today, lang)
        epub = render.epub(sections, today, lang, out)
        if a.preview:
            (out / "letter.html").write_text(html, encoding="utf-8")
            (out / "letter.txt").write_text(text, encoding="utf-8")
            print(f"Preview in {out}")
            return 0
        try:
            post.send(mail, f"{WORDS[lang]['letter']}, {long_date(today, lang)}", text, html, epub, packages)
        except Exception as e:
            print(f"morgenbrief: not sent: {type(e).__name__}: {e}", file=sys.stderr)
            return 1
    state.save(c["data"], memory)
    print("Letter sent")
    return 0


if __name__ == "__main__":
    sys.exit(main())
