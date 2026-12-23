import json
import smtplib
import tomllib
import xml.dom.minidom
import zipfile
from datetime import date, datetime
from pathlib import Path

import pytest

from morgenbrief import __main__ as cli
from morgenbrief import config, music, news, render, weather
from morgenbrief.model import Block, Section

ROOT = Path(__file__).parent.parent
DAY = date(2026, 12, 23)
SECTIONS = [Section("Lesen & mehr", [
    Block("كتاب", "h", "ar"), Block("a < b\nc", "p", "de", [(1, "x & y")]),
    Block("Schlagzeile", "li", link="https://example.org/?a=1&b=2"), Block("Ende", "note")])]


def test_example_config_is_valid():
    c = config.load(ROOT / "morgenbrief.example.toml")
    assert c["sections"] == ["weather", "today", "outlook", "news", "reading"]


@pytest.mark.parametrize("text", [
    'langauge = "de"', 'timezone = "Mars"', 'sections = ["weather"]', '[news]\nname = "x"',
    '[[reading]]\ntitle = "a"\nlanguage = "de"', "x ="])
def test_mistakes_in_the_config_are_named(tmp_path, text):
    (tmp_path / "c.toml").write_text(text)
    with pytest.raises(config.ConfigError):
        config.load(tmp_path / "c.toml")


def test_weather_line():
    rain = [0.0] * 24
    rain[7] = 1.25
    data = {"daily": {"temperature_2m_max": [6.6], "temperature_2m_min": [-0.4], "weather_code": [61]},
            "hourly": {"precipitation": rain}}
    assert weather.describe(data, "Berlin", "de") == "Berlin: Leichter Regen, 0 bis 7 °C. Am Morgen 1,2 mm Niederschlag."


def test_news(web):
    web.pages["/f"] = ("<rss version='2.0'><channel>" + "".join(
        f"<item><title>T{i} &amp;amp; mehr</title><link>{'javascript:x' if i else 'https://e.org/0'}</link>"
        "<description>&lt;p&gt;Text&lt;/p&gt;</description></item>" for i in range(3)) + "</channel></rss>").encode()
    c = {"language": "de", "news": [{"name": "A", "url": web.url + "/f", "count": 2, "summaries": True},
                                    {"name": "B", "url": web.url + "/gone"}]}
    blocks = news.section(c).blocks
    assert [b.text for b in blocks] == ["A", "T0 & mehr", "Text", "T1 & mehr", "Text", "B",
                                        "„B“ war nicht erreichbar."]
    assert [b.link for b in blocks if b.kind == "li"] == ["https://e.org/0", ""]


def test_music_library(tmp_path):
    (tmp_path / "l.txt").write_bytes("Name\tArtist\tAlbum\tPlays\tLast Played\r"
                                     "s1\tA\tX\t2\t01.02.2020, 10:00\rs2\tA\tX\t1\t03.02.2020, 10:00\r".encode("utf-16"))
    assert music.albums(tmp_path / "l.txt") == [{"artist": "A", "album": "X", "plays": 3, "last": date(2020, 2, 3)}]
    c = {"language": "en", "base": tmp_path, "music": {"library": "l.txt"}}
    assert music.section(c, DAY).blocks[0].text == "A: X (not played for a long time)"


def test_rendering(tmp_path):
    text = render.text(SECTIONS, DAY, "de")
    assert "a (x & y) < b" in text and "https://example.org/?a=1&b=2" in text
    page = render.page(SECTIONS, DAY, "de")
    assert '<h3 lang="ar" dir="rtl">' in page and "(x &amp; y)</span> &lt; b<br/>c" in page
    with zipfile.ZipFile(render.epub(SECTIONS, DAY, "de", tmp_path)) as z:
        assert z.infolist()[0].filename == "mimetype" and not z.infolist()[0].compress_type
        for name in z.namelist():
            if name.endswith(("xhtml", "opf", "xml")):
                xml.dom.minidom.parseString(z.read(name))


class Server:
    sent, fail = [], False

    def __init__(self, *a, **k):
        pass

    __enter__ = lambda self: self
    __exit__ = lambda self, *a: None
    login = lambda self, *a: None

    def send_message(self, m):
        if self.fail:
            raise smtplib.SMTPServerDisconnected("gone")
        self.sent.append(m)


def test_state_is_kept_only_after_sending(tmp_path, monkeypatch):
    (tmp_path / "b").mkdir()
    (tmp_path / "b" / "1.txt").write_text("Ein Satz. " * 200)
    (tmp_path / ".env").write_text("SMTP_USER=me@example.org\nSMTP_PASSWORD='geheim'\n")
    (tmp_path / "morgenbrief.toml").write_text(
        'language = "de"\n[mail]\nhost = "h"\nto = ["a@example.org"]\nkindle = "k@example.org"\n'
        '[[reading]]\ntitle = "Buch"\nfolder = "b"\nlanguage = "de"\nwords = [50, 60]\n')
    for name in ("SMTP_USER", "SMTP_PASSWORD"):
        monkeypatch.setenv(name, "")
        monkeypatch.delenv(name)
    monkeypatch.setattr(smtplib, "SMTP_SSL", Server)
    run = lambda *a: cli.main(["-c", str(tmp_path / "morgenbrief.toml"), *a])
    state = tmp_path / "data" / "state.json"

    assert run("--preview", str(tmp_path / "p")) == 0
    assert (tmp_path / "p" / "letter.html").exists() and not state.exists()
    monkeypatch.setattr(Server, "fail", True)
    assert run() == 1 and not state.exists()
    monkeypatch.setattr(Server, "fail", False)
    assert run() == 0
    assert json.loads(state.read_text())["reading"]["Buch"]["place"]["position"]
    letter, kindle = Server.sent
    assert [p.get_filename() for p in letter.iter_attachments()] == [f"morgenbrief-{datetime.now(config.load(tmp_path / 'morgenbrief.toml')['tz']):%Y-%m-%d}.epub"]
    assert kindle["To"] == "k@example.org" and "geheim" not in letter.as_string()


def test_version():
    import morgenbrief
    assert tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]["version"] == morgenbrief.__version__
