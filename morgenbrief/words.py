"""Everything the letter itself says, in German and English."""
from __future__ import annotations

from datetime import date

WORDS = {
    "de": {
        "letter": "Morgenbrief", "weather": "Wetter", "today": "Heute", "outlook": "Ausblick",
        "news": "Nachrichten", "music": "Musik", "new_words": "Neue Wörter", "all_day": "ganztägig",
        "until": "bis", "nothing": "Keine Termine.", "nothing_ahead": "Keine Termine in den nächsten Tagen.",
        "others": "Zur Abstimmung", "failed": "{} ist heute nicht verfügbar.",
        "calendar_failed": "Der Kalender „{}“ war nicht erreichbar, hier können Termine fehlen.",
        "news_failed": "„{}“ war nicht erreichbar.",
        "no_glosses": "Heute ohne Worterklärungen, Claude war nicht erreichbar.",
        "again": "Der Abschnitt kommt noch einmal.",
        "no_cards": "Heute ohne Lernkarten, Claude war nicht erreichbar.",
        "cards": "{} Lernkarten im Anhang.", "end": "Schluss", "rain": "{} mm Niederschlag",
        "never_played": "noch nie gehört", "long_ago": "lange nicht gehört", "contents": "Inhalt",
        "parts": ["nachts", "am Morgen", "am Vormittag", "am Nachmittag", "am Abend"],
        "days": ["Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag"],
        "months": ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September",
                   "Oktober", "November", "Dezember"],
        "sky": {0: "Klar", 1: "Überwiegend klar", 2: "Teils bewölkt", 3: "Bedeckt", 45: "Nebel", 48: "Reifnebel",
                51: "Leichter Niesel", 53: "Niesel", 55: "Starker Niesel", 56: "Gefrierender Niesel",
                57: "Gefrierender Niesel", 61: "Leichter Regen", 63: "Regen", 65: "Starker Regen",
                66: "Gefrierender Regen", 67: "Gefrierender Regen", 71: "Leichter Schneefall", 73: "Schneefall",
                75: "Starker Schneefall", 77: "Schneegriesel", 80: "Leichte Schauer", 81: "Schauer",
                82: "Heftige Schauer", 85: "Schneeschauer", 86: "Starke Schneeschauer", 95: "Gewitter",
                96: "Gewitter mit Hagel", 99: "Gewitter mit Hagel"},
    },
    "en": {
        "letter": "Morning letter", "weather": "Weather", "today": "Today", "outlook": "Coming up",
        "news": "News", "music": "Music", "new_words": "New words", "all_day": "all day",
        "until": "until", "nothing": "No appointments.", "nothing_ahead": "No appointments in the next days.",
        "others": "For coordination", "failed": "{} is not available today.",
        "calendar_failed": "The calendar “{}” could not be reached, appointments may be missing here.",
        "news_failed": "“{}” could not be reached.",
        "no_glosses": "No glosses today, Claude could not be reached.",
        "again": "This passage will come again.",
        "no_cards": "No cards today, Claude could not be reached.",
        "cards": "{} cards attached.", "end": "end", "rain": "{} mm of precipitation",
        "never_played": "never played", "long_ago": "not played for a long time", "contents": "Contents",
        "parts": ["at night", "early morning", "before noon", "in the afternoon", "in the evening"],
        "days": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
        "months": ["January", "February", "March", "April", "May", "June", "July", "August", "September",
                   "October", "November", "December"],
        "sky": {0: "Clear", 1: "Mostly clear", 2: "Partly cloudy", 3: "Overcast", 45: "Fog", 48: "Rime fog",
                51: "Light drizzle", 53: "Drizzle", 55: "Heavy drizzle", 56: "Freezing drizzle",
                57: "Freezing drizzle", 61: "Light rain", 63: "Rain", 65: "Heavy rain", 66: "Freezing rain",
                67: "Freezing rain", 71: "Light snow", 73: "Snow", 75: "Heavy snow", 77: "Snow grains",
                80: "Light showers", 81: "Showers", 82: "Violent showers", 85: "Snow showers",
                86: "Heavy snow showers", 95: "Thunderstorm", 96: "Thunderstorm with hail",
                99: "Thunderstorm with hail"},
    },
}


def long_date(d: date, lang: str) -> str:
    w = WORDS[lang]
    day, month = w["days"][d.weekday()], w["months"][d.month - 1]
    return f"{day}, {d.day}. {month}" if lang == "de" else f"{day}, {d.day} {month}"
