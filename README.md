# Morgenbrief

*Deutsch: [README.de.md](README.de.md)*

A quiet letter that arrives by mail every morning: weather, today's appointments, a few headlines, and the next
pages of the book you are reading. Foreign-language texts get glosses right in the line, and the new words come
along as an Anki package. The letter is also attached as an ePub and can go to your Kindle.

<img src="docs/letter.png" width="420" alt="A letter with weather, appointments and a passage by Kafka with English glosses">

*Made-up appointments.*

## What is in it

| | |
|---|---|
| **Weather** | one line for your town, from [Open-Meteo](https://open-meteo.com), no account needed |
| **Today, coming up** | appointments from any iCal address or CalDAV server (iCloud, Nextcloud, Fastmail), with recurring ones; other people's calendars listed separately; fixed lines per weekday |
| **News** | headlines from the RSS feeds you choose |
| **Reading** | a passage a day from your own text files, in the original wording. With glosses for what is above your level, an Anki package with the new words, or cards about the content. Without a book, Claude writes a practice text |
| **Music** | one album a day from your own library, preferably one you have not heard for long |

Everything is optional. The letter is in English or German, the texts can be in any language, right-to-left scripts included.

**Facts stay facts.** Weather, appointments, news and music never pass through a language model. Claude only sees the
reading passage, and only to explain words, make cards or write a practice text. If Claude or a server cannot be reached,
the letter comes anyway and says what is missing.

## Setup

You need Python 3.11 or later and a mail account that can send by SMTP.

    git clone https://github.com/moschle/morgenbrief
    cd morgenbrief
    python3 -m venv .venv && .venv/bin/pip install .
    cp morgenbrief.example.toml morgenbrief.toml
    cp .env.example .env && chmod 600 .env

Choose what you want in `morgenbrief.toml`, put passwords and secret addresses into `.env`, then look at the result
without sending anything:

    .venv/bin/morgenbrief --preview out        # open out/letter.html
    .venv/bin/morgenbrief                      # sends it

- **Mail:** many providers want an app password instead of your normal one (Gmail: Google account, Security, App passwords; host `smtp.gmail.com`).
- **Kindle:** set `kindle` and allow the sender in your Amazon account under "Personal Document Settings".
- **Claude:** glosses, cards and practice texts need a key from [platform.claude.com](https://platform.claude.com) as `ANTHROPIC_API_KEY`. It costs money depending on use, and the passages are sent to Anthropic.

### Every morning

On a computer that is always on, with `crontab -e`:

    0 6 * * * cd /path/to/morgenbrief && .venv/bin/morgenbrief >> letter.log 2>&1

Or on GitHub, without a computer of your own:

1. Create a new **private** repository and push a copy of this one to it. Keep it private: it will hold your texts and your reading position. The workflow refuses to run in a public one.
2. Delete the last three lines of `.gitignore` and commit your `morgenbrief.toml` and `texts/`.
3. Under Settings > Secrets and variables > Actions, add the values from `.env` as secrets and the variable `MORGENBRIEF` = `on`.
4. Start "Letter" once by hand under Actions. Further secrets also need a line in `.github/workflows/letter.yml`, where the time is set, too.

## Your books

Put `.txt` or `.md` files into a folder; they are read in the order of their names. A blank line separates paragraphs,
a first line `# Title` names the text, `## ` marks a heading. ePubs without copy protection can be converted with
[pandoc](https://pandoc.org): `pandoc book.epub -t plain --wrap=none -o texts/german/01_book.txt`

To leave out words you already know, export your deck from Anki as "Notes in Plain Text" and enter the file as `known`.

The reading position is in `data/state.json`. It only moves on once a letter has been sent; a second run on the same day
repeats the passage. Delete the file to start from the beginning.

## Development

    pip install -e ".[test]" && pytest

The tests run against a small local web server, a real CalDAV server ([Radicale](https://radicale.org)) and an imitation of the Claude API.

## Donate

Morgenbrief is free and will stay free. If you like: [Liberapay](https://liberapay.com/moschle) · [Ko-fi](https://ko-fi.com/moschle)

## License

[MIT](LICENSE). Weather data by [Open-Meteo.com](https://open-meteo.com) (CC BY 4.0). Kafka's text is in the public domain. Built with Claude Code.
