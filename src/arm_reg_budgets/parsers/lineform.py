"""Long tables "budget lines x amounts": the budget of one community or its execution.

Every row has the official line code in the first columns («Տողի NN»). Section 6 of the budget (functional x economic) repeats the
functional line and lists under it economic articles: such rows have no line code, the article stands in its own column or in brackets
at the end of the name.
"""

import itertools
import re
from dataclasses import dataclass

from .grid import Sheet, fold, squash
from .lines import codebook
from .matrix import measure_of

ARTICLE_RE = re.compile(r"\(\s*(?:հոդ\w*\.?\s*)?([4589]\d{3})\s*\)?\s*$|^\W*([4589]\d{3})\b|[-–]\s*([45]\d{3})\s*$")
PLAN_COLUMNS = (
    (re.compile(r"ինն\s*ամ|9\s*ամ|iii\s*եռ|երրորդ\s*եռ|3-?րդ\s*եռ"), "plan_9m"),
    (re.compile(r"կիսամ|ii\s*եռ|երկրորդ\s*եռ|2-?րդ\s*եռ|6\s*ամ"), "plan_h1"),
    (re.compile(r"i\s*եռ|առաջին\s*եռ|1-?ին\s*եռ|1\s*եռ|3\s*ամ"), "plan_q1"),
)


@dataclass
class Record:
    row: int
    col: int
    line_code: str
    article_code: str | None
    label: str
    measure: str
    part: str
    year: int | None
    value: float


def code_at(sheet: Sheet, row: int, col: int) -> str | None:
    value = sheet.num.get((row, col))
    if value is not None:
        text = f"{value:.10g}"
    else:
        text = sheet.text.get((row, col), "").strip(" .*՝`")
    return text if re.fullmatch(r"\d{4}", text) and text in codebook() else None


def find_code_column(sheet: Sheet) -> tuple[int, dict[int, str]] | None:
    best = None
    for col in range(1, min(sheet.max_col, 6) + 1):
        codes = {row: code for row in range(1, sheet.max_row + 1) if (code := code_at(sheet, row, col))}
        if len(codes) < 5 or len(set(codes.values())) < 0.6 * len(codes):
            continue
        order = [int(c) for _, c in sorted(codes.items())]
        rising = sum(b >= a for a, b in itertools.pairwise(order))
        if rising < 0.85 * (len(order) - 1):
            continue
        if best is None or len(codes) > len(best[1]):
            best = (col, codes)
    return best


def deficit_row(sheet: Sheet) -> tuple[int, dict[int, str]] | None:
    """Section 4 of the budget is one line: 8000, surplus or deficit."""
    head = sheet.head_text(12).lower()
    if not re.search(r"հավելուրդ|դեֆիցիտ|պակասուրդ", head):
        return None
    for col in range(1, min(sheet.max_col, 4) + 1):
        codes = {row: "8000" for row in range(1, sheet.max_row + 1) if code_at(sheet, row, col) == "8000"}
        if len(codes) == 1:
            return col, codes
    return None


def name_column(sheet: Sheet, code_col: int, rows: list[int]) -> int | None:
    score: dict[int, int] = {}
    for row in rows:
        for col in range(code_col + 1, min(sheet.max_col, code_col + 7) + 1):
            text = sheet.text.get((row, col))
            if text:
                score[col] = score.get(col, 0) + len(re.findall(r"[Ա-և]", text))
    return max(score, key=score.get) if score and max(score.values()) > 5 * len(rows) else None


def part_of(path: list[str]) -> str:
    for text in reversed(path):
        key = fold(text)
        if "վարչական" in key and "ֆոնդային" not in key:
            return "admin"
        if "ֆոնդային" in key and "վարչական" not in key:
            return "fund"
        if key.startswith("ընդամեն"):
            return "total"
    return "total"


def column_measure(path: list[str]) -> str | None:
    whole = " ".join(path).lower()
    leaf = path[-1].lower() if path else ""
    if "%" in leaf or "տոկոս" in leaf or re.search(r"տարբեր|շեղ|աճ[իը]?\b|կշիռ", whole):
        return None
    if re.search(r"փաստ|կատարող|կատարվ|կատ\.", whole) and not re.search(r"չկատար", whole):
        return "actual"
    if "ճշտ" in whole or "ճշգրտ" in whole or "փոփոխ" in whole:
        return "plan_adjusted"
    for pattern, name in PLAN_COLUMNS:
        if pattern.search(whole):
            return name
    if re.search(r"հաշվետու ժամանակ", whole) and re.search(r"ծրագ|պլան", whole):
        return "plan_period"
    return measure_of(path) if path and measure_of(path) in ("balance_start",) else "plan_annual"


def value_columns(sheet: Sheet, name_col: int, codes: dict[int, str], bottom: int) -> list[tuple[int, str, str, int | None]]:
    """(column, measure, part, year named in the header)."""
    top = max(1, bottom - 9)
    header = sheet.filled(top, bottom)
    # the header starts below the title: titles are merged over most of the table or stand alone
    starts = [r for (r, c), v in header.items() if re.search(r"տողի|տող\s*n|n\s*n|եկամտատես|բյուջետային ծախսեր|գործառական|անվանում", v.lower())]
    top = min(starts) if starts else top
    out = []
    for col in range(name_col + 1, sheet.max_col + 1):
        numbers = sum((row, col) in sheet.num for row in codes)
        if numbers < max(1, 0.03 * len(codes)):
            continue
        texts = [sheet.text.get((row, col), "") for row in codes]
        if sum(len(t) > 12 for t in texts) > 0.2 * len(codes):
            continue
        path: list[str] = []
        for row in range(top, bottom + 1):
            value = header.get((row, col))
            if value and not re.fullmatch(r"[\d.]+", value) and (not path or fold(path[-1]) != fold(value)):
                path.append(value)
        if re.search(r"հոդված|տողի|n\s*n", " ".join(path).lower()) and not re.search(r"ընդամեն|մաս|պլան|փաստ|գումար", " ".join(path).lower()):
            continue
        articles = sum(4000 < sheet.num.get((row, col), 0) < 9000 and sheet.num[row, col] == int(sheet.num[row, col]) for row in codes)
        if articles > 0.8 * numbers and numbers >= 5:
            continue
        years = re.findall(r"20[0-3]\d", " ".join(path))
        found = (column_measure(path), part_of(path), int(years[-1]) if years else None)
        # working columns to the right of the form have no caption or repeat one
        if not found[0] or (not path and out) or found in [o[1:] for o in out]:
            continue
        out.append((col, *found))
    if out and all(p == "total" for _, _, p, _ in out) and len(out) == 3 and len({m for _, m, _, _ in out}) == 1:
        # a header lost in the conversion: the standard order is total, administrative part, fund part
        out = [(c, m, p, y) for (c, m, _, y), p in zip(out, ("total", "admin", "fund"))]
    return out


def article_of(sheet: Sheet, row: int, name_col: int, code_col: int, label: str) -> str | None:
    match = ARTICLE_RE.search(label)
    if match:
        return next(g for g in match.groups() if g)
    for col in range(code_col, name_col + 3):
        if col == name_col:
            continue
        text = sheet.label(row, col)
        if re.fullmatch(r"[4589]\d{3}", text) and col != code_col:
            return text
    return None


def parse(sheet: Sheet) -> tuple[list[Record], dict] | None:
    found = find_code_column(sheet) or deficit_row(sheet)
    if not found:
        return None
    code_col, codes = found
    rows = sorted(codes)
    name_col = name_column(sheet, code_col, rows)
    if name_col is None:
        return None
    bottom = rows[0] - 1
    columns = value_columns(sheet, name_col, codes, bottom)
    if not columns:
        return None
    records: list[Record] = []
    current = None
    crossed = 0
    for row in range(rows[0], sheet.max_row + 1):
        label = squash(sheet.text.get((row, name_col), ""))
        code = codes.get(row)
        article = None
        if code:
            current = code
            if code[0] in "23":
                article = None
        elif current and current[0] in "23" and label:
            article = article_of(sheet, row, name_col, code_col, label)
            if not article:
                continue
            crossed += 1
        else:
            continue
        for col, measure, part, year in columns:
            value = sheet.num.get((row, col))
            if value is not None:
                records.append(Record(row, col, current, article, label, measure, part, year, value))
    head = " ".join(sheet.label(r, c) for r, c in sorted(sheet.text) if r <= bottom)[:600]
    first = codes[rows[0]][0]
    kind = {"1": "revenue", "2": "functional", "3": "functional", "4": "economic", "5": "economic", "6": "economic", "8": "financing"}[first]
    if kind == "functional" and crossed > 10:
        kind = "functional_economic"
    return records, {"kind": kind, "head": head, "columns": columns, "codes": len(codes), "crossed": crossed}
