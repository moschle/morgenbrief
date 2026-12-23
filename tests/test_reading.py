import json
import sqlite3
import zipfile
from datetime import date

import pytest

from morgenbrief import reading
from morgenbrief.model import Block

DAY = date(2026, 12, 23)


def book(folder, name="01_a.txt", paragraphs=10, size=50):
    folder.mkdir(exist_ok=True)
    text = "# Book\n\n" + "\n\n".join(f"P{i} " + "word " * (size - 2) + "end." for i in range(paragraphs))
    (folder / name).write_text(text, encoding="utf-8")


def test_passages_cover_everything_once(tmp_path):
    book(tmp_path / "b")
    place, seen, headings = {}, [], []
    while passage := reading.next_passage(tmp_path / "b", place, [100, 160], "en"):
        heading, paragraphs, place = passage
        assert 50 <= sum(len(p.split()) for p in paragraphs) <= 210
        seen += [p.split()[0] for p in paragraphs]
        headings.append(heading)
    assert seen == [f"P{i}" for i in range(10)]
    assert headings[0].startswith("Book (") and headings[-1] == "Book"


def test_a_long_paragraph_is_cut_between_sentences(tmp_path):
    (tmp_path / "02_My_book.txt").write_text("Eins zwei drei vier. " * 100, encoding="utf-8")
    heading, paragraphs, place = reading.next_passage(tmp_path, {}, [80, 120], "de")
    assert heading.startswith("My book (")
    assert len(paragraphs) == 1 and paragraphs[0].endswith("vier.") and len(paragraphs[0].split()) == 120
    assert reading.next_passage(tmp_path, place, [80, 120], "de")[1][0].startswith("Eins")


def test_glosses_sit_behind_the_word():
    b = [Block("Er steht auf und geht. Der Aufstand steht noch bevor.", "p", "de")]
    placed = reading.place_glosses(b, [
        {"form": "steht", "base": "stehen", "meaning": "stands", "kind": "word"},
        {"form": "steht auf", "base": "aufstehen", "meaning": "gets up", "kind": "phrase"},
        {"form": "stand", "base": "Stand", "meaning": "wrong", "kind": "word"}], "de")
    # the phrase locks its words, "stand" inside "Aufstand" is no word
    assert [(b[0].text[:at].split()[-1], m) for at, m in b[0].glosses] == [("auf", "gets up"), ("steht", "stands")]
    assert placed[1]["sentence"] == "Der Aufstand steht noch bevor."


def test_persian_half_space_and_known_words(tmp_path):
    b = [Block("کتاب‌ها را می‌خواند. کتاب خوب است.", "p", "fa")]
    reading.place_glosses(b, [{"form": "کتاب", "base": "کتاب", "meaning": "book", "kind": "word"}], "fa")
    assert b[0].text[:b[0].glosses[0][0]].endswith(". کتاب")
    (tmp_path / "k.txt").write_text("#separator:tab\nكِتاب\tBuch\nder Baum (Pl. Bäume)\ttree\n", encoding="utf-8")
    known = reading.known_words(tmp_path / "k.txt")
    assert reading.norm("کتاب") in known and "baum" in known


@pytest.fixture
def setup(tmp_path, claude):
    book(tmp_path / "b")
    c = {"base": tmp_path, "language": "en", "claude": {"model": "m", "effort": "low"}}
    r = {"title": "German", "folder": "b", "language": "de", "words": [100, 160], "glosses": True, "cards": "words"}
    claude.answers["glosses"] = {"glosses": [
        {"form": "word", "base": "das Wort", "meaning": "word (n.)", "kind": "word"},
        {"form": "P0", "base": "P0", "meaning": "a name", "kind": "name"},
        {"form": "missing", "base": "missing", "meaning": "x", "kind": "word"}]}
    return r, c, tmp_path


def test_words_become_cards_once(setup):
    r, c, out = setup
    state = {}
    section, packages = reading.section(r, c, DAY, state, out)
    assert section.blocks[1].glosses == [(7, "word")]
    assert [b.text for b in section.blocks[-2:]] == ["New words", "das Wort"]
    with zipfile.ZipFile(packages[0]) as z:
        z.extract("collection.anki2", out)
    notes = sqlite3.connect(out / "collection.anki2").execute("select flds from notes").fetchall()
    assert len(notes) == 1 and "das Wort" in notes[0][0]
    # sent twice on one day: the same letter; the day after: the next passage, no second card
    again, packages = reading.section(r, c, DAY, state, out)
    assert again == section and packages
    after, packages = reading.section(r, c, date(2026, 12, 24), state, out)
    assert after.blocks[1].text != section.blocks[1].text and not packages


def test_without_claude_the_passage_waits_two_days(setup, claude):
    r, c, out = setup
    state = {}
    claude.stop = "refusal"
    first = [reading.section(r, c, date(2026, 12, d), state, out)[0].blocks[1].text[:2] for d in (1, 2, 3, 4)]
    assert first == ["P0", "P0", "P0", "P3"]


def test_knowledge_cards_and_topics(setup, claude):
    r, c, out = setup
    claude.answers["cards"] = {"cards": [{"question": "Who?", "answer": "She <b>", "context": ""}], "summary": "S"}
    state = {}
    _, packages = reading.section({**r, "glosses": False, "cards": "knowledge"}, c, DAY, state, out)
    assert packages and state["reading"]["German"]["summaries"][0][2] == "S"
    claude.answers = {"text": {"title": "T", "text": "a word\n\nb"}, **claude.answers}
    section, _ = reading.section({**r, "title": "X", "folder": None, "topics": ["one", "two"]}, c, DAY, state, out)
    assert [b.text for b in section.blocks[:3]] == ["T", "a word", "b"]


def test_the_request_is_closed_and_complete(setup, claude):
    r, c, out = setup
    reading.section(r, c, DAY, {}, out)
    sent = next(s for p, s in claude.requests if p.startswith("/v1/messages"))
    schema = sent["output_config"]["format"]["schema"]
    assert schema["additionalProperties"] is False
    assert schema["properties"]["glosses"]["items"]["required"] == ["form", "base", "meaning", "kind"]
    assert "P0 word" in json.dumps(sent)
