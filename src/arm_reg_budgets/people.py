"""Names of natural persons in the sources: found by a surname next to a given name from data/reference/given_names.csv.

Officials sign with an initial («Ա. Գևորգյան») and are left as they are. A full name is a teacher, a debtor or a supplier: lists of them are
not loaded, a single name in a row is replaced by PERSON.
"""

import csv
import functools
import re

from . import config

PERSON = "ֆիզիկական անձ"
LIST_SIZE = 3
ENDING = "(?:ին|ից|ի|ը|ն)?"
SURNAME = "(?:(?<!ութ)յանց|(?<!ութ)յան|ենց|ունց)"  # not «հանրապետության»
SURNAME_RE = re.compile(SURNAME, re.IGNORECASE)
WORD_RE = re.compile("[ա-և]+")
INITIAL_RE = re.compile(rf"\W*(?:[ա-և]{{1,2}}[.․,]\s*){{1,2}}[ա-և]{{3,}}{SURNAME}\W*(?:/.*)?", re.IGNORECASE)
STAFF_RE = re.compile(r"հաստիք|դրույք", re.IGNORECASE)
# schools, streets and events that are named after somebody
NAMED_AFTER_RE = re.compile(r"անվ|դպրոց|դպ\.|փող|պողոտ|պուրակ|հրապարակ|ՈԱԿ|թանգարան|թատրոն|քոլեջ|վարժարան|մշակույթ|ծննդյան|ամյակ|հուշարձան|արձան|մրցան|մարզպետ|նախարար", re.IGNORECASE)
RESIDENT_RE = re.compile(r"բնակիչ|քաղաքացի\s|(?<![ա-և])ա/?ձ(?![ա-և])", re.IGNORECASE)

# statements of the treasury account (payments to single people) and tables with numbers of identity documents
IDENTITY_RE = re.compile(r"client-treasury|սոց\W*քարտ|սոցիալական քարտ|անձն\.\s*[A-ZԱ]{1,2}\s*\d|անձնագրի (համար|սերիա)", re.IGNORECASE)


@functools.lru_cache
def given_names() -> frozenset[str]:
    with open(config.REFERENCE_DIR / "given_names.csv", encoding="utf-8", newline="") as file:
        return frozenset(row["name_hy"].lower() for row in csv.DictReader(file))


@functools.lru_cache
def place_names() -> frozenset[str]:
    with open(config.REFERENCE_DIR / "communities.csv", encoding="utf-8", newline="") as file:
        return frozenset(row["name_hy"].lower() for row in csv.DictReader(file))


@functools.lru_cache
def name_re() -> re.Pattern:
    given = "|".join(sorted(given_names(), key=len, reverse=True))
    surname = rf"[ա-և]{{2,}}{SURNAME}{ENDING}"
    return re.compile(rf"(?<![ա-և])(?:{surname}\s+(?:{given}){ENDING}(?:\s+[ա-և]{{2,}}ի(?![ա-և]))?|(?:{given})\s+(?:[ա-և]{{2,}}ի\s+)?{surname})(?![ա-և])", re.IGNORECASE)


@functools.lru_cache(maxsize=200_000)
def names_in(text: str | None) -> tuple[str, ...]:
    if not text or not SURNAME_RE.search(text):
        return ()
    words = {re.sub(f"(?<=[ա-և]{{3}}){ENDING}$", "", word) for word in WORD_RE.findall(text.lower())} | set(WORD_RE.findall(text.lower()))
    if not words & given_names() or (NAMED_AFTER_RE.search(text) and not RESIDENT_RE.search(text)):
        return ()
    return tuple(name_re().findall(text))


def mask(text: str | None) -> str | None:
    """The name, and with it the taxpayer or social number, is replaced; the rest of the text stays."""
    if not names_in(text):
        return text
    return re.sub(r"\s{2,}", " ", re.sub(r"\d{8,}", "", name_re().sub(PERSON, text))).strip()


def mask_item(text: str | None) -> str | None:
    """A line of an estimate that is only a surname is a creditor or an employee, unless a settlement has this name (Աբովյան)."""
    if text and re.fullmatch(f"[ա-և]{{2,}}{SURNAME}", text.strip(), re.IGNORECASE) and text.strip().lower() not in place_names():
        return PERSON
    return mask(text)


def is_staff_list(text: dict, numbers: dict) -> bool:
    """Rows «position, A. Surname, rate, salary»: here the initial does not mark a signature."""
    if not any(STAFF_RE.search(value) for value in text.values()):
        return False
    named = {row for (row, _), value in text.items() if len(value) < 45 and INITIAL_RE.fullmatch(value)}
    return sum(sum(row == other for other, _ in numbers) >= 2 for row in named) >= LIST_SIZE


def has_identity(texts) -> bool:
    low = "\n".join(texts).lower()
    return any(word in low for word in ("client-treasury", "սոց", "անձն")) and bool(IDENTITY_RE.search(low))


def is_list(texts, rows: int = 0) -> bool:
    """`rows`: a table that is understood as a budget is a list of people only if they fill a quarter of its rows."""
    found = {name.lower() for text in texts if len(text) < 80 for name in names_in(text)}
    return len(found) >= max(LIST_SIZE, rows / 4)
