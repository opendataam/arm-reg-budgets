"""Reporting period from a title: «2026թ. հոկտեմբերի 31-ի դրությամբ», «01.10.2017թ.», «2019թ. առաջին եռամսյակ», «9 ամիս».

A report is always cumulative from 1 January. "As of the 1st" means the end of the previous day, so a report as of 1 January
covers the whole previous year.
"""

import calendar
import datetime as dt
import re
from dataclasses import dataclass

from .grid import squash

MONTHS = ("հունվար", "փետրվար", "մարտ", "ապրիլ", "մայիս", "հունիս", "հուլիս", "օգոստոս", "սեպտեմբեր", "հոկտեմբեր", "նոյեմբեր", "դեկտեմբեր")
MONTH_RE = "|".join(MONTHS)
YEAR = r"(20[0-3]\d)"
QUARTERS = {"iv": 4, "iii": 3, "ii": 2, "i": 1, "առաջին": 1, "երկրորդ": 2, "երրորդ": 3, "չորրորդ": 4, "1": 1, "2": 2, "3": 3, "4": 4}
ORDINAL = r"(iv|iii|ii|i|առաջին|երկրորդ|երրորդ|չորրորդ|[1-4])"


# «նախարարի 2013 թվականի փետրվարի 4-ի N 104-Ն հրամանի»: the date of an order printed on the form is not the period of the report
ORDER_RE = re.compile(r"20[0-3]\d\s*(?:թվական\w*|թ\w*)?.{0,45}?(?:\bn|№|\bթիվ)\s*[\d\s\W]{0,12}\w{0,2}\W{0,4}(?:հրաման|որոշ)\w*")


@dataclass(frozen=True)
class Period:
    year: int
    months: int
    as_of: dt.date
    # date, quarter, half, months, year
    kind: str


def _full(year: int, months: int, kind: str) -> Period:
    return Period(year, months, dt.date(year, months, calendar.monthrange(year, months)[1]), kind)


def _date(year: int, month: int, day: int) -> Period | None:
    try:
        date = dt.date(year, month, day)
    except ValueError:
        if not (1 <= month <= 12 and 28 <= day <= 31):
            return None
        date = dt.date(year, month, calendar.monthrange(year, month)[1])
    if date.day <= 3:
        date = date.replace(day=1) - dt.timedelta(days=1)
    elif date.day >= 25:
        # «30.12.2025» stands for the whole month
        date = date.replace(day=calendar.monthrange(date.year, date.month)[1])
    return Period(date.year, date.month, date, "date")


def normalise(text: str | None) -> str:
    low = squash(text).lower().replace("․", ".").replace("՝", " ").replace("`", " ")
    low = re.sub(r"[«»\"“”_\u00ad]", " ", low)
    low = re.sub(r"\s+", " ", low)
    for wrong, right in (("հոկտոմբեր", "հոկտեմբեր"), ("սեպտենբեր", "սեպտեմբեր"), ("նոյենբեր", "նոյեմբեր"), ("դեկտենբեր", "դեկտեմբեր"), ("փետրվրի", "փետրվարի")):
        low = low.replace(wrong, right)
    low = ORDER_RE.sub(" ", low)
    # «01,01,2018թ», «30.06,.2025»
    low = re.sub(r"(?<!\d)(?<!\d[.,])(\d{1,2})\s*[.,]{1,2}\s*(\d{1,2})\s*[.,]{1,2}\s*(20[0-3]\d)(?!\d)", r"\1.\2.\3", low)
    # «01,10 2021», «01,102021», «01 07. 2020»: one of the two points is lost
    low = re.sub(r"(?<!\d)(?<!\d[.,])(\d{2})(?:\s*[.,]{1,2}\s*(\d{2})\s*|\s+(\d{2})\s*[.,]\s*)(20[0-3]\d)(?!\d)", lambda m: f"{m[1]}.{m[2] or m[3]}.{m[4]}", low)
    # «31.03. 23 թ»
    return re.sub(r"(?<![\d.])(\d{1,2}\s*\.\s*\d{1,2}\s*\.)\s*([12]\d)\s*(?=թ)", r"\1 20\2", low)


def parse(text: str | None) -> Period | None:
    low = normalise(text)
    dates = [m for m in re.finditer(rf"(?<![\d.])(\d{{1,2}})\s*[./]\s*(\d{{1,2}})\s*[./]\s*{YEAR}", low) if _date(int(m[3]), int(m[2]), int(m[1]))]
    if dates:
        match = dates[0]
        # «01.01.2021թ. - 01.04.2021թ. ժամանակահատվածի համար»: the end of the range is the date of the report
        if len(dates) > 1 and re.fullmatch(r"\W*(?:թ\w*)?\W*(?:ից)?\W*(?:մինչև|մինչեւ)?\W*", low[dates[0].end():dates[1].start()]):
            match = dates[1]
        return _date(int(match[3]), int(match[2]), int(match[1]))
    match = re.search(rf"(?<!\d){YEAR}\s*[-.]?\s*(?:թվական\w*|թ)?[-\s.,ի]*({MONTH_RE})\w*\s*[-.]?\s*(\d{{1,2}})(?!\d)", low)
    if match and (found := _date(int(match[1]), MONTHS.index(match[2]) + 1, int(match[3]))):
        return found
    match = re.search(rf"({MONTH_RE})\w*\s*(\d{{1,2}})\s*-?\s*ի?\s*,?\s*{YEAR}", low) or re.search(rf"(?<!\d)(\d{{1,2}})\s*({MONTH_RE})\w*\s*,?\s*{YEAR}", low)
    if match:
        a, b = match[1], match[2]
        month, day = (a, b) if a in MONTHS else (b, a)
        if found := _date(int(match[3]), MONTHS.index(month) + 1, int(day)):
            return found
    # «2013թ. 01.05 դրությամբ»
    match = re.search(rf"(?<![\d.]){YEAR}\s*(?:թվական\w*|թ)?[\s.]*(\d{{1,2}})\.(\d{{1,2}})\s*\.?-?\s*ի?\s*դրությ", low)
    if match and (found := _date(int(match[1]), int(match[3]), int(match[2]))):
        return found
    years = [int(y) for y in re.findall(rf"(?<!\d){YEAR}(?!\d)", low)]
    if not years:
        return None
    year = years[-1]
    if re.search(rf"(?<!\w){ORDINAL}\s*-?\s*(?:ին|րդ)?\s*կիսա", low):
        match = re.search(rf"(?<!\w){ORDINAL}\s*-?\s*(?:ին|րդ)?\s*կիսա", low)
        return _full(year, 6 * min(2, QUARTERS[match[1]]), "half")
    if "կիսամ" in low:
        return _full(year, 6, "half")
    if match := re.search(rf"(?<!\w){ORDINAL}\s*-?\s*(?:ին|րդ)?\s*եռամ", low):
        return _full(year, 3 * QUARTERS[match[1]], "quarter")
    if (match := re.search(r"(?<!\d)(\d{1,2})\s*-?\s*(?:րդ|ին)?\s*ամ[իս]", low)) and 1 <= int(match[1]) <= 12:
        return _full(year, int(match[1]), "months")
    if "ինն ամ" in low or "ինը ամ" in low:
        return _full(year, 9, "months")
    if match := re.search(rf"({MONTH_RE})\w*(?:\s+ամս\w*)?", low):
        return _full(year, MONTHS.index(match[1]) + 1, "months")
    return _full(year, 12, "year")


def dates_in(text: str | None) -> set[tuple[int, int]]:
    """(year, months) of every full date: some headings keep the date of an old report next to the new one."""
    found = (_date(int(m[3]), int(m[2]), int(m[1])) for m in re.finditer(rf"(?<![\d.])(\d{{1,2}})\s*[./]\s*(\d{{1,2}})\s*[./]\s*{YEAR}", normalise(text)))
    return {(p.year, p.months) for p in found if p}


def years_of(text: str | None) -> list[int]:
    return [int(y) for y in re.findall(rf"(?<!\d){YEAR}(?!\d)", squash(text))]
