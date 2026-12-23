"""Headlines from RSS and Atom feeds."""
from __future__ import annotations

import html
import re
import sys

import feedparser

from .fetch import fetch
from .model import Block, Section
from .words import WORDS


def plain(s: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]*>", " ", s)).split())


def shorten(s: str, most: int = 280) -> str:
    if len(s) <= most:
        return s
    cut = s[:most]
    stop = max(cut.rfind(x) for x in (". ", "! ", "? ", "؟ ", "。"))
    return cut[:stop + 1] if stop > most // 3 else cut.rsplit(" ", 1)[0] + " …"


def section(c: dict) -> Section:
    w, blocks = WORDS[c["language"]], []
    for source in c["news"]:
        lang = source.get("language", "")
        blocks.append(Block(source["name"], "h"))
        try:
            feed = feedparser.parse(fetch(source["url"]))
            entries = [e for e in feed.entries if plain(e.get("title", ""))][:source.get("count", 5)]
            if not entries:
                raise ValueError("no entries")
        except Exception as e:
            print(f"news {source['name']}: {e}", file=sys.stderr)
            blocks.append(Block(w["news_failed"].format(source["name"]), "note"))
            continue
        for e in entries:
            link = e.get("link", "")
            blocks.append(Block(plain(e["title"]), "li", lang,
                                link=link if link.startswith(("http://", "https://")) else ""))
            summary = plain(e.get("summary", ""))
            if source.get("summaries") and summary:
                blocks.append(Block(shorten(summary), "p", lang))
    return Section(w["news"], blocks)
