# Morgenbrief

*English: [README.md](README.md)*

Ein ruhiger Brief, der jeden Morgen per Mail kommt: Wetter, die Termine des Tages, ein paar Schlagzeilen und die nächsten
Seiten aus dem Buch, das man gerade liest. Fremdsprachige Texte bekommen Worterklärungen direkt in der Zeile, die neuen
Wörter liegen als Anki-Paket bei. Der Brief hängt auch als ePub an und kann an den Kindle gehen.

<img src="docs/brief.png" width="420" alt="Ein Brief mit Wetter, Terminen und Versen von Saadi mit deutschen Worterklärungen">

*Termine erfunden.*

## Was drinsteht

| | |
|---|---|
| **Wetter** | eine Zeile für den eigenen Ort, von [Open-Meteo](https://open-meteo.com), ohne Konto |
| **Heute, Ausblick** | Termine von jeder iCal-Adresse und jedem CalDAV-Server (iCloud, Nextcloud, Fastmail), auch wiederkehrende; Kalender anderer stehen getrennt; feste Zeilen je Wochentag |
| **Nachrichten** | Schlagzeilen aus selbst gewählten RSS-Feeds |
| **Lektüre** | jeden Tag ein Abschnitt aus eigenen Textdateien, im Originalwortlaut. Mit Erklärungen für alles, was über dem eigenen Niveau liegt, einem Anki-Paket der neuen Wörter oder Karten zum Inhalt. Ohne Buch schreibt Claude einen Übungstext |
| **Musik** | jeden Tag ein Album aus der eigenen Mediathek, am liebsten ein lange nicht gehörtes |

Alles ist abwählbar. Der Brief ist deutsch oder englisch, die Texte können in jeder Sprache sein, auch von rechts nach links.

**Fakten bleiben Fakten.** Wetter, Termine, Nachrichten und Musik gehen nie durch ein Sprachmodell. Claude sieht nur den
Leseabschnitt, und nur, um Wörter zu erklären, Karten zu machen oder einen Übungstext zu schreiben. Ist Claude oder ein
Server nicht erreichbar, kommt der Brief trotzdem und sagt, was fehlt.

## Einrichten

Nötig sind Python ab 3.11 und ein Mailkonto, das per SMTP verschicken kann.

    git clone https://github.com/moschle/morgenbrief
    cd morgenbrief
    python3 -m venv .venv && .venv/bin/pip install .
    cp morgenbrief.example.toml morgenbrief.toml
    cp .env.example .env && chmod 600 .env

In `morgenbrief.toml` auswählen, was man möchte (`language = "de"` für einen deutschen Brief), Passwörter und geheime
Adressen in `.env` eintragen, dann das Ergebnis ansehen, ohne etwas zu verschicken:

    .venv/bin/morgenbrief --preview out        # out/letter.html öffnen
    .venv/bin/morgenbrief                      # verschickt ihn

- **Mail:** Viele Anbieter verlangen ein App-Passwort statt des normalen (Gmail: Google-Konto, Sicherheit, App-Passwörter; Server `smtp.gmail.com`).
- **Kindle:** `kindle` eintragen und den Absender im Amazon-Konto unter „Einstellungen für persönliche Dokumente“ erlauben.
- **Claude:** Worterklärungen, Karten und Übungstexte brauchen einen Schlüssel von [platform.claude.com](https://platform.claude.com) als `ANTHROPIC_API_KEY`. Das kostet je nach Nutzung Geld, und die Abschnitte gehen an Anthropic.

### Jeden Morgen

Auf einem Rechner, der immer läuft, mit `crontab -e`:

    0 6 * * * cd /pfad/zu/morgenbrief && .venv/bin/morgenbrief >> letter.log 2>&1

Oder bei GitHub, ohne eigenen Rechner:

1. Ein neues **privates** Repository anlegen und eine Kopie von diesem hineinschieben. Es muss privat bleiben, denn dort liegen dann die eigenen Texte und der Lesestand. In einem öffentlichen startet der Ablauf nicht.
2. Die letzten drei Zeilen in `.gitignore` löschen, `morgenbrief.toml` und `texts/` einchecken.
3. Unter Settings > Secrets and variables > Actions die Werte aus `.env` als Secrets anlegen, dazu die Variable `MORGENBRIEF` = `on`.
4. „Letter“ unter Actions einmal von Hand starten. Weitere Secrets brauchen auch eine Zeile in `.github/workflows/letter.yml`; dort steht auch die Uhrzeit.

## Eigene Bücher

`.txt`- oder `.md`-Dateien in einen Ordner legen; gelesen wird in der Reihenfolge der Dateinamen. Eine Leerzeile trennt
Absätze, eine erste Zeile `# Titel` benennt den Text, `## ` ist eine Zwischenüberschrift. ePubs ohne Kopierschutz wandelt
[pandoc](https://pandoc.org) um: `pandoc buch.epub -t plain --wrap=none -o texts/persisch/01_buch.txt`

Damit bekannte Wörter keine Erklärung bekommen, den Stapel in Anki als „Notizen in Klartext“ exportieren und die Datei
als `known` eintragen.

Der Lesestand liegt in `data/state.json`. Er rückt erst weiter, wenn ein Brief verschickt ist; ein zweiter Lauf am selben
Tag wiederholt den Abschnitt. Ohne die Datei beginnt alles von vorn.

## Entwicklung

    pip install -e ".[test]" && pytest

Die Tests laufen gegen einen kleinen lokalen Webserver, einen echten CalDAV-Server ([Radicale](https://radicale.org)) und eine Nachbildung der Claude-API.

## Spenden

Der Morgenbrief ist kostenlos und bleibt es. Wer mag: [Liberapay](https://liberapay.com/moschle) · [Ko-fi](https://ko-fi.com/moschle)

## Lizenz

[MIT](LICENSE). Wetterdaten von [Open-Meteo.com](https://open-meteo.com) (CC BY 4.0). Kafkas Text ist gemeinfrei. Gebaut mit Claude Code.
