"""Anki packages. Importing the same package twice does not create duplicates."""
from __future__ import annotations

import hashlib
import html
import re
import unicodedata
from pathlib import Path

import genanki

from .model import is_rtl

CSS = """.card { font-family: Georgia, serif; font-size: 22px; line-height: 1.5; text-align: center; padding: 12px; }
.small { font-size: 16px; opacity: .7; margin: 1em auto 0; max-width: 34em; }"""

WORDS = genanki.Model(
    1840275133, "Morgenbrief Word", css=CSS,
    fields=[{"name": "Word"}, {"name": "Meaning"}, {"name": "Sentence"}],
    templates=[
        {"name": "Word to meaning", "qfmt": "{{Word}}",
         "afmt": '{{FrontSide}}<hr id="answer">{{Meaning}}<div class="small">{{Sentence}}</div>'},
        {"name": "Meaning to word", "qfmt": "{{Meaning}}",
         "afmt": '{{FrontSide}}<hr id="answer">{{Word}}<div class="small">{{Sentence}}</div>'}])

KNOWLEDGE = genanki.Model(
    1840275134, "Morgenbrief Knowledge", css=CSS,
    fields=[{"name": "Question"}, {"name": "Answer"}, {"name": "Context"}],
    templates=[{"name": "Question", "qfmt": "{{Question}}",
                "afmt": '{{FrontSide}}<hr id="answer">{{Answer}}<div class="small">{{Context}}</div>'}])


def _write(notes: list[genanki.Note], r: dict, day: str, out: Path) -> Path:
    name = r.get("deck", r["title"])
    deck = genanki.Deck(int(hashlib.sha256(name.encode()).hexdigest()[:8], 16) | 1 << 30, name)
    for n in notes:
        deck.add_note(n)
    plain = unicodedata.normalize("NFKD", r["title"]).encode("ascii", "ignore").decode()
    slug = re.sub(r"\W+", "-", plain).strip("-").lower() or f"deck-{deck.deck_id}"
    path = out / f"{slug}-{day}.apkg"
    genanki.Package(deck).write_to_file(str(path))
    return path


def word_package(glosses: list[dict], r: dict, day: str, out: Path) -> Path:
    from .reading import norm

    def foreign(s: str) -> str:
        return (f'<span lang="{html.escape(r["language"])}" dir="{"rtl" if is_rtl(r["language"]) else "ltr"}">'
                f"{html.escape(s)}</span>") if s else ""

    return _write([genanki.Note(
        WORDS, [foreign(g["base"]), html.escape(g["meaning"]), foreign(g["sentence"])],
        guid=genanki.guid_for("morgenbrief", r["language"], norm(g["base"])), tags=["morgenbrief", day])
        for g in glosses], r, day, out)


def knowledge_package(cards: list[dict], r: dict, day: str, out: Path) -> Path:
    return _write([genanki.Note(
        KNOWLEDGE, [html.escape(x[k]) for k in ("question", "answer", "context")],
        guid=genanki.guid_for("morgenbrief", r["title"], x["question"]), tags=["morgenbrief", day])
        for x in cards], r, day, out)
