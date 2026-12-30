"""Wide tables "communities x budget lines": the periodic reports on the revenues and expenditures of community budgets.

Rows are communities, columns are budget lines with their official line codes («տող 1111»), each split into the annual plan,
the plan of the period, the actual amount and percentages. The header takes 3-8 rows of merged cells; it ends with a row of column
numbers. Percentages are derived values and are not loaded: they stay in raw_cell.
"""

import itertools
import re
from dataclasses import dataclass

from .grid import Sheet, fold, squash
from .lines import resolve

NAME_RE = re.compile(r"^(?:մարզի\s+)?(?:համայնքի|համայնքների)?\s*(?:/?բնակավայրի/?\s*)?անվանում|^համայնք(?:ը|ներ|ի|ներ[իը])?$", re.IGNORECASE)
TOTAL_RE = re.compile(r"^(ընդամեն|ընդամնե|ընդհանուր|գումար|մարզ(ում|ը|ի)?$|մարզիընդ|ամբողջ|համայնքներըընդ|բոլոր)")
PCT_RE = re.compile(r"%|տոկոս\w*\s*$|կատ\.", re.IGNORECASE)


# the indicators the marzes add to the official form have a single column without a measure in its caption
MEMO_MEASURES = {
    "M05": "actual", "M08": "actual", "M09": "actual", "M10": "actual", "M11": "actual", "M12": "actual",
    "M13": "balance_start", "M14": "balance_start", "M16": "balance_start",
}


@dataclass
class Column:
    col: int
    path: list[str]
    measure: str
    part: str
    code: str | None
    label: str


def find_header(sheet: Sheet) -> tuple[int, int, int, int] | None:
    """(first header row, name column, last header row, first data row)."""
    heads = [k for k, v in sheet.text.items() if k[0] <= 20 and k[1] <= 5 and NAME_RE.match(squash(v))]
    if not heads:
        return None
    top, name_col = min(heads)
    for r1, c1, r2, _ in sheet.merged:
        if (r1, c1) == (top, name_col):
            top = r1
    for row in range(top + 1, min(top + 14, sheet.max_row)):
        values = [sheet.num[row, c] for c in range(name_col, sheet.max_col + 1) if (row, c) in sheet.num]
        steps = sum(b - a == 1 for a, b in itertools.pairwise(values))
        if len(values) >= 4 and steps >= 0.6 * (len(values) - 1) and values[0] <= 5:
            return top, name_col, row - 1, row + 1
    # no numbering row: the data start at the first row with a name and mostly numbers
    for row in range(top + 1, min(top + 14, sheet.max_row)):
        numbers = sum((row, c) in sheet.num for c in range(name_col + 1, sheet.max_col + 1))
        if (row, name_col) in sheet.text and numbers >= 3 and not any(r1 <= row <= r2 and r1 < row and c1 <= name_col <= c2 for r1, c1, r2, c2 in sheet.merged):
            return top, name_col, row - 1, row
    return None


def measure_of(path: list[str]) -> str | None:
    """plan_annual, plan_period, actual, balance_start; None for percentages and unknown columns."""
    leaf = path[-1].lower()
    whole = " ".join(path).lower()
    # «փաստ. Կատ.» is the actual amount, «կատ. %-ը» is the percentage
    if "%" in leaf or (PCT_RE.search(leaf) and not re.match(r"\W*փաստ", leaf)):
        return "percent"
    if "տարեսկզբի մնաց" in whole or "տարեսկզբին մնաց" in whole:
        return "balance_start"
    if "փաստ" in leaf or "կատարողական" in leaf or "կատարվ" in leaf:
        return "actual"
    if "տարբ" in leaf or "շեղ" in leaf:
        return "difference"
    if re.search(r"ծրագ|պլան|հաշվարկ|նախատես", leaf):
        return "plan_annual" if re.search(r"տարեկ|տարվա|ճշտված", leaf) else "plan_period"
    if re.search(r"տարեկ", leaf):
        return "plan_annual"
    if len(path) > 1:
        return measure_of(path[:-1]) if re.fullmatch(r"\W*(հաշվետու ժամանակա\s?շրջան|\d+)\W*", leaf) else None
    return None


def is_measure_text(text: str) -> bool:
    low = text.lower()
    return bool(
        re.match(r"^\W*(ծրագիր|պլան|փաստ|հաշվարկ|տարեկան|կատ|հաշվետու|\d{4}\s*թ|\d+$)", low) or PCT_RE.search(low)
        and "տող" not in low
    )


ADMIN_RE = re.compile(r"(ընդամենը)?(տող\d{4})?(ընդամենը)?(վարչական|վարչականմաս|վարչականբյուջե|վարչականբյուջեն|տող\d{4}վարչականմաս)")
FUND_RE = re.compile(r"(ընդամենը)?(տող\d{4})?(ընդամենը)?(ֆոնդային|ֆոնդայինմաս|ֆոնդայինբյուջե|ֆոնդայինբյուջեն|տող\d{4}ֆոնդայինմաս)")


def columns(sheet: Sheet, top: int, name_col: int, bottom: int) -> list[Column]:
    header = sheet.filled(top, bottom)
    out = []
    keys: list[list[str]] = []
    for col in range(name_col + 1, sheet.max_col + 1):
        path: list[str] = []
        for row in range(top, bottom + 1):
            value = header.get((row, col))
            if value and (not path or fold(path[-1]) != fold(value)):
                path.append(value)
        if not path:
            continue
        measure = measure_of(path)
        if measure is None and re.search(r"ժամանակա\s?շրջան", path[-1].lower()) and out and out[-1].path[:-1] == path[:-1]:
            # the captions under «Հաշվետու ժամանակաշրջան» are lost: the order is plan, actual, percentage
            measure = {"plan_annual": "plan_period", "plan_period": "actual", "actual": "percent"}.get(out[-1].measure)
        labels = [p for p in path if not is_measure_text(p)]
        whole = fold(" ".join(labels))
        part = "total"
        for text in reversed(labels):
            key = fold(text)
            # «(տող 2911 վ.մ.)»: the part is abbreviated next to the code
            if short := re.search(r"\d{4}\s*(?:(վ)|(ֆ(?:ոնդ)?))[./\s]+մ\b", text.lower()):
                part = "admin" if short[1] else "fund"
                break
            if ADMIN_RE.fullmatch(key):
                part = "admin"
                break
            if FUND_RE.fullmatch(key):
                part = "fund"
                break
        # the nearest label that names a budget line; the labels above it are its parents
        code = next((c for c in map(resolve, reversed(labels)) if c), None)
        if code is None and (part != "total" or whole == "ընդամենը") and not re.search(r"[ա-ֆ]{4}", re.sub(r"ընդամենը|վարչական|ֆոնդային|մաս|բյուջե\w*", "", " ".join(labels).lower())):
            code = "TOTAL"
        if measure is None and code in MEMO_MEASURES:
            measure = MEMO_MEASURES[code]
        out.append(Column(col, path, measure or "unknown", part, code, " > ".join(labels) or whole))
        keys.append([fold(p) for p in labels])
    # «Ընդամենը | վարչական մաս | ֆոնդային մաս» under one line: the first of the three is the total, whatever stands above
    siblings = {tuple(k[:-1]) for k in keys if k and (ADMIN_RE.fullmatch(k[-1]) or FUND_RE.fullmatch(k[-1]))}
    for column, key in zip(out, keys):
        if key and key[-1] == "ընդամենը" and tuple(key[:-1]) in siblings:
            column.part = "total"
    share_captions(out)
    top_line = grand_total(out)
    for column in out:
        if column.code == "TOTAL":
            column.code = top_line
    return out


def share_captions(columns_: list[Column]) -> None:
    """In headers without merged cells the caption stands only over the plan, and the actual column next to it is bare."""
    pairs = [(left, right) for left, right in itertools.pairwise(columns_) if right.col == left.col + 1 and left.measure.startswith("plan") and right.measure == "actual"]
    bare = [right for left, right in pairs if left.code and all(is_measure_text(text) for text in right.path)]
    # a long caption can go on over the actual column: then a table made only of such pairs is enough
    if len(bare) < 3 or len(bare) * 2 < len(pairs) and len(pairs) * 2 < 0.9 * len(columns_):
        return
    for left, right in pairs:
        # a text over the actual column is the end of the caption that begins on its left
        right.code, right.part, right.label = left.code, left.part, left.label
        right.path = [text for text in left.path if not is_measure_text(text)] + right.path[-1:]


def grand_total(columns_: list[Column]) -> str | None:
    """Line of the grand total of the table, by the classification of its other columns."""
    first = [c.code[0] for c in columns_ if c.code and c.code[0].isdigit()]
    if not first:
        return None
    digit = max(set(first), key=first.count)
    return {"1": "1000", "2": "2000", "3": "2000", "4": "4000", "5": "4000", "6": "4000"}.get(digit)


def rows(sheet: Sheet, name_col: int, first: int) -> list[tuple[int, str, bool]]:
    """(row, community name, is total)."""
    out = []
    for row in range(first, sheet.max_row + 1):
        name = squash(sheet.text.get((row, name_col), ""))
        if not name:
            # the total row often has its caption in the number column
            name = squash(sheet.text.get((row, name_col - 1), "")) if name_col > 1 else ""
            if not TOTAL_RE.match(fold(name)):
                continue
        if not re.search(r"[ա-ֆ]", name.lower()):
            continue
        out.append((row, name, bool(TOTAL_RE.match(fold(name)))))
    return out
