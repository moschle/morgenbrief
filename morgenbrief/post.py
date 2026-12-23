"""Sends the letter by mail, and to a Kindle if you like."""
from __future__ import annotations

import os
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formatdate, make_msgid
from pathlib import Path

from .config import ConfigError, secret


def _addresses(value: str | list[str]) -> list[str]:
    return [value] if isinstance(value, str) else list(value)


def settings(c: dict) -> dict:
    """Everything needed for sending, checked before any work is done."""
    m = c["mail"]
    s = {"host": m.get("host"), "port": m.get("port", 465),
         "user": secret(m.get("user_env", "SMTP_USER")), "password": secret(m.get("password_env", "SMTP_PASSWORD")),
         "to": _addresses(m.get("to") or os.environ.get("MORGENBRIEF_TO", "").split()),
         "kindle": _addresses(m.get("kindle") or os.environ.get("MORGENBRIEF_KINDLE", "").split())}
    s["sender"] = m.get("sender") or s["user"]
    if not s["host"]:
        raise ConfigError("[mail] needs host")
    if not s["to"] and not s["kindle"]:
        raise ConfigError("[mail] needs to or kindle (or MORGENBRIEF_TO / MORGENBRIEF_KINDLE)")
    return s


def _message(s: dict, to: list[str], subject: str) -> EmailMessage:
    m = EmailMessage()
    m["From"], m["To"], m["Subject"] = s["sender"], ", ".join(to), subject
    m["Date"], m["Message-ID"] = formatdate(localtime=True), make_msgid("morgenbrief")
    return m


def _attach(m: EmailMessage, path: Path) -> None:
    kind = ("application", "epub+zip") if path.suffix == ".epub" else ("application", "octet-stream")
    m.add_attachment(path.read_bytes(), maintype=kind[0], subtype=kind[1], filename=path.name)


def send(s: dict, subject: str, text: str, html: str, epub: Path, packages: list[Path]) -> None:
    messages = []
    if s["to"]:
        m = _message(s, s["to"], subject)
        m.set_content(text, cte="base64")
        m.add_alternative(html, subtype="html", cte="base64")
        for path in [epub, *packages]:
            _attach(m, path)
        messages.append(m)
    if s["kindle"]:
        m = _message(s, s["kindle"], subject)
        m.set_content(subject)
        _attach(m, epub)
        messages.append(m)
    context = ssl.create_default_context()
    if s["port"] == 465:
        server = smtplib.SMTP_SSL(s["host"], s["port"], timeout=60, context=context)
    else:
        server = smtplib.SMTP(s["host"], s["port"], timeout=60)
    with server:
        if s["port"] != 465:
            server.starttls(context=context)
        server.login(s["user"], s["password"])
        for m in messages:
            server.send_message(m)
