"""The letter as data. Text, HTML and ePub are all rendered from these two classes."""
from __future__ import annotations

from dataclasses import dataclass, field

RTL = {"ar", "arc", "ckb", "dv", "fa", "he", "ps", "sd", "syr", "ug", "ur", "yi"}


def is_rtl(lang: str) -> bool:
    return lang.split("-")[0].lower() in RTL


@dataclass
class Block:
    text: str
    kind: str = "p"                 # p, li, h (heading inside a section), note
    lang: str = ""                  # empty: the language of the letter
    glosses: list[tuple[int, str]] = field(default_factory=list)   # (position in text, meaning)
    link: str = ""


@dataclass
class Section:
    title: str
    blocks: list[Block]
