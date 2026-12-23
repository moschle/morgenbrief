"""Plain text, HTML and ePub from the same sections."""
from __future__ import annotations

import html
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path

from .model import Block, Section, is_rtl
from .words import WORDS, long_date

CSS = """body { font-family: Georgia, 'Times New Roman', serif; line-height: 1.55; }
h1 { font-size: 1.5em; font-weight: normal; margin: 0 0 1.6em; }
h2 { font-size: 1.15em; font-weight: bold; margin: 2em 0 .5em; }
h3 { font-size: 1em; font-weight: normal; font-style: italic; margin: 1.2em 0 .4em; }
p { margin: 0 0 .7em; }
ul { list-style: none; margin: 0 0 .7em; padding: 0; }
li { margin: 0 0 .35em; }
a { color: inherit; }
.note { font-size: .9em; font-style: italic; }
.gloss { font-size: .8em; opacity: .75; }
[dir=rtl] { text-align: right; font-size: 1.15em; line-height: 1.9; font-style: normal; }
[dir=rtl] .gloss { font-size: .7em; }"""


def _text(b: Block) -> str:
    out, last = "", 0
    for at, meaning in b.glosses:
        out += b.text[last:at] + f" ({meaning})"
        last = at
    return out + b.text[last:]


def text(sections: list[Section], day: date, lang: str) -> str:
    out = [long_date(day, lang)]
    for s in sections:
        out.append("\n" + s.title.upper())
        for b in s.blocks:
            line = _text(b)
            out.append({"li": "– " + line, "h": "\n" + line}.get(b.kind, line)
                       + (f"\n  {b.link}" if b.link else "") + ("\n" if b.kind == "p" and b.lang else ""))
    return "\n".join(out).strip() + "\n"


def _inline(b: Block, lang: str) -> str:
    def esc(s: str) -> str:
        return html.escape(s).replace("\n", "<br/>")

    out, last = "", 0
    for at, meaning in b.glosses:
        out += esc(b.text[last:at]) + f' <span class="gloss" lang="{lang}" dir="ltr">({html.escape(meaning)})</span>'
        last = at
    out += esc(b.text[last:])
    return f'<a href="{html.escape(b.link)}">{out}</a>' if b.link else out


def body(sections: list[Section], day: date, lang: str) -> str:
    out = [f"<h1>{html.escape(long_date(day, lang))}</h1>"]
    for n, s in enumerate(sections):
        out.append(f'<h2 id="s{n}">{html.escape(s.title)}</h2>')
        in_list = False
        for b in s.blocks:
            if (b.kind == "li") != in_list:
                in_list = not in_list
                out.append("<ul>" if in_list else "</ul>")
            attrs = ""
            if b.lang:
                attrs = f' lang="{html.escape(b.lang)}" dir="{"rtl" if is_rtl(b.lang) else "ltr"}"'
            if b.kind == "note":
                attrs += ' class="note"'
            tag = {"li": "li", "h": "h3"}.get(b.kind, "p")
            out.append(f"<{tag}{attrs}>{_inline(b, lang)}</{tag}>")
        if in_list:
            out.append("</ul>")
    return "\n".join(out)


def page(sections: list[Section], day: date, lang: str) -> str:
    return (f'<!DOCTYPE html>\n<html lang="{lang}"><head><meta charset="utf-8"/>'
            '<meta name="viewport" content="width=device-width, initial-scale=1"/>'
            f"<title>{html.escape(long_date(day, lang))}</title><style>\n{CSS}\n</style></head>\n"
            '<body><div style="max-width:36em;margin:0 auto;padding:1.5em 1em;font-size:17px">\n'
            f"{body(sections, day, lang)}\n</div></body></html>\n")


def epub(sections: list[Section], day: date, lang: str, out: Path) -> Path:
    title = html.escape(f"{WORDS[lang]['letter']} {day.isoformat()}")
    head = ('<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE html>\n<html xmlns="http://www.w3.org/1999/xhtml" '
            f'xmlns:epub="http://www.idpf.org/2007/ops" lang="{lang}" xml:lang="{lang}"><head><title>{title}</title>')
    links = "".join(f'<li><a href="letter.xhtml#s{n}">{html.escape(s.title)}</a></li>' for n, s in enumerate(sections))
    files = {
        "META-INF/container.xml":
            '<?xml version="1.0" encoding="UTF-8"?>\n<container version="1.0" '
            'xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile '
            'full-path="book/book.opf" media-type="application/oebps-package+xml"/></rootfiles></container>',
        "book/book.opf":
            '<?xml version="1.0" encoding="UTF-8"?>\n<package xmlns="http://www.idpf.org/2007/opf" version="3.0" '
            'unique-identifier="id"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/">'
            f'<dc:identifier id="id">morgenbrief-{day.isoformat()}</dc:identifier><dc:title>{title}</dc:title>'
            f"<dc:language>{lang}</dc:language><dc:creator>Morgenbrief</dc:creator>"
            f'<meta property="dcterms:modified">{datetime.now(timezone.utc):%Y-%m-%dT%H:%M:%SZ}</meta></metadata>'
            '<manifest><item id="letter" href="letter.xhtml" media-type="application/xhtml+xml"/>'
            '<item id="css" href="style.css" media-type="text/css"/>'
            '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/></manifest>'
            '<spine><itemref idref="letter"/></spine></package>',
        "book/letter.xhtml": head + '<link rel="stylesheet" type="text/css" href="style.css"/></head>\n<body>\n'
                             + body(sections, day, lang) + "\n</body></html>",
        "book/nav.xhtml": head + f'</head><body><nav epub:type="toc"><h1>{WORDS[lang]["contents"]}</h1>'
                                 f"<ol>{links}</ol></nav></body></html>",
        "book/style.css": CSS,
    }
    path = out / f"morgenbrief-{day.isoformat()}.epub"
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("mimetype", "application/epub+zip", zipfile.ZIP_STORED)
        for name, content in files.items():
            z.writestr(name, content)
    return path
