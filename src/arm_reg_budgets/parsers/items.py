"""Tables "items x amounts" without official line codes: estimates of schools and other state organisations (SNCO), treasury reports of
institutions, budgets of the marz administrations.

Rows are income and expense items in free wording, columns are plan, cash, actual, quarters. `parse_matrix` reads the transposed
variant, where rows are institutions and columns are items (form N 3 of the Ministry of Finance order 104-N of 4 February 2013).
"""

import itertools
import re
from dataclasses import dataclass

from .grid import Sheet, fold, squash
from .matrix import NAME_RE as COMMUNITY_RE

HEAD_RE = re.compile(
    r"անվանում|հոդված|ցուցանիշ|տող[իի]?\s*n|եկամուտների|ծախսերի|հաստատված|ծրագ|փաստ|դրամարկղ|բյուջե|եռամսյակ|կիսամյակ|գումար|տարեկան|"
    r"ամիս|n\s*n|հ/հ|տարբեր|շեղ|նախահաշ|կանխատես|պլան|տարի|տարեսկիզբ|տարեվերջ|ընդամենը|ընթացք|մնացորդ",
    re.IGNORECASE,
)
INSTITUTION_HEAD_RE = re.compile(r"(պոակ|հոակ|դպրոց|կազմակերպ|հիմնարկ|հաստատ)\w*[\s\u00ad\u058a-]*(ների|ի)?\s*անվանում|^պոակ", re.IGNORECASE)
ARTICLE_RE = re.compile(r"^\s*(\d{4})(?:00)?\s*$")
PROGRAM_RE = re.compile(r"^\s*(1\d{3}|[13][12]\d{3})\s*$")

MEASURES = (
    ("percent", r"%|տոկոս|կշիռ"),
    ("difference", r"տարբեր|շեղում|շեղ\.|աճ\s*\(|ավելացում"),
    ("change", r"փոփոխութ"),
    ("cash", r"դրամարկղ"),
    ("actual", r"փաստ|կատարող|կատարվ|կատ\."),
    ("financing", r"ֆինանսավոր(ում|վ)"),
    ("debt_start", r"պարտք.*(տարեսկ|սկզբ)|տարեսկ.*պարտք"),
    ("debt_end", r"պարտք.*(տարեվ|վերջ)|տարեվ.*պարտք"),
    ("balance_start", r"մնացորդ.*(տարեսկ|սկզբ)|(տարեսկ|սկզբ).*մնացորդ"),
    ("balance_end", r"մնացորդ.*(տարեվ|վերջ)|(տարեվ|վերջ).*մնացորդ"),
    ("plan_9m", r"ինն\s*ամ|9\s*ամ|iii\s*եռամ|երրորդ\s*եռամ|3-?րդ\s*եռամ"),
    ("plan_h1", r"կիսամ|(?<!i)ii\s*եռամ|երկրորդ\s*եռամ|2-?րդ\s*եռամ|6\s*ամ"),
    ("plan_q1", r"(?<!i)i\s*եռամ|առաջին\s*եռամ|1-?ին\s*եռամ|1\s*եռամ|(?<!\d)3\s*ամ"),
    ("plan_adjusted", r"ճշտ|ճշգրտ|վերանայ"),
    ("plan_annual", r"ծրագ|պլան|հաստատ|նախահաշ|նախատես|տարեկան|բյուջե|հատկաց|գումար|կանխատես|տարի|թիվ|\d{4}\s*թ"),
)
MEASURES = tuple((name, re.compile(pattern)) for name, pattern in MEASURES)


@dataclass
class ItemRecord:
    row: int
    col: int
    entity: str | None
    item: str
    item_no: str
    article_code: str | None
    program_code: str | None
    measure: str
    column_label: str
    year: int | None
    value: float


def measure_of(path: list[str]) -> str:
    """The most specific header cell decides; a "programme" cell may carry a quarter."""
    for text in reversed(path):
        low = text.lower()
        for name, pattern in MEASURES:
            if pattern.search(low):
                return name
    whole = " ".join(path).lower()
    return next((name for name, pattern in MEASURES if pattern.search(whole)), "other")


def _armenian(text: str) -> int:
    return len(re.findall(r"[Ա-և]", text))


def is_code_column(values: list[float]) -> bool:
    """Numbers of articles or programmes, not amounts."""
    whole = [v for v in values if v == int(v)]
    return len(values) >= 3 and len(whole) == len(values) and sum(4000 <= v < 9000 or 400000 <= v < 900000 or 11000 <= v < 13000 or 31000 <= v < 33000 for v in values) > 0.7 * len(values)


def layout(sheet: Sheet) -> tuple[int, int, int, list[int]] | None:
    """(name column, first header row, first data row, value columns)."""
    letters: dict[int, int] = {}
    for (row, col), text in sheet.text.items():
        if col <= 8:
            letters[col] = letters.get(col, 0) + min(_armenian(text), 80)
    if not letters:
        return None
    best = None
    for name_col in sorted(letters, key=letters.get, reverse=True)[:3]:
        rows = [r for (r, c), t in sheet.text.items() if c == name_col and _armenian(t) >= 3 and any((r, k) in sheet.num for k in range(name_col + 1, sheet.max_col + 1))]
        if len(rows) >= 4 and (best is None or len(rows) > len(best[1])):
            best = (name_col, sorted(rows))
    if best is None:
        return None
    name_col, rows = best
    # the numbering row «1 2 3 4» ends the header
    numbering = None
    for row in range(1, min(rows[-1], 45)):
        values = [sheet.num[row, c] for c in range(1, sheet.max_col + 1) if (row, c) in sheet.num]
        if len(values) >= 3 and all(v == int(v) and 0 < v <= 80 for v in values) and all(b - a == 1 for a, b in itertools.pairwise(values)) and _armenian(sheet.text.get((row, name_col), "")) < 3:
            numbering = row
            break
    first = min((r for r in rows if not numbering or r > numbering), default=None)
    if first is None:
        return None
    if numbering and first - numbering > 12:
        numbering = None
    head_end = (numbering or first) - 1
    head_start = head_end + 1
    for row in range(head_end, max(0, head_end - 9), -1):
        texts = [sheet.label(row, c) for c in range(1, sheet.max_col + 1) if (row, c) in sheet.text]
        right = [t for c in range(name_col + 1, sheet.max_col + 1) if (t := sheet.label(row, c))]
        if texts and right and any(HEAD_RE.search(t) for t in texts):
            head_start = row
        elif head_start <= head_end and texts and not right:
            break
    columns = []
    for col in range(name_col + 1, sheet.max_col + 1):
        values = [sheet.num[r, col] for r in range(first, sheet.max_row + 1) if (r, col) in sheet.num]
        if values and not is_code_column(values):
            columns.append(col)
    if not columns or (head_start > head_end and len(columns) > 2):
        return None
    return name_col, head_start, first, columns


def header_path(header: dict, top: int, bottom: int, col: int) -> list[str]:
    path: list[str] = []
    for row in range(top, bottom + 1):
        value = header.get((row, col))
        if value and _armenian(value) + len(re.findall(r"20\d\d|%", value)) and (not path or fold(path[-1]) != fold(value)):
            path.append(value)
    return path


def clean_item(text: str) -> str:
    text = squash(text).strip(" -–՝`.,:")
    return re.sub(r"^\d{1,2}(\.\d{1,2})*[.)]\s*", "", text)


def parse(sheet: Sheet) -> tuple[list[ItemRecord], dict] | None:
    found = layout(sheet)
    if not found:
        return None
    name_col, top, first, columns = found
    header = sheet.filled(top, first - 1)
    described = []
    for col in columns:
        path = header_path(header, top, first - 1, col)
        if not path and len(columns) > 2:
            continue
        # a table without a header has one column of amounts: the estimate itself
        measure = measure_of(path) if path else "plan_annual"
        years = re.findall(r"20[0-3]\d", " ".join(path))
        if measure in ("percent", "difference"):
            continue
        described.append((col, measure, " > ".join(path)[:300], int(years[-1]) if years else None))
    if not described:
        return None
    records: list[ItemRecord] = []
    program = None
    for row in range(first, sheet.max_row + 1):
        label = squash(sheet.text.get((row, name_col), ""))
        if _armenian(label) < 3:
            continue
        article = None
        for col in range(1, sheet.max_col + 1):
            if col == name_col or any(col == c[0] for c in described):
                continue
            text = sheet.label(row, col)
            if ARTICLE_RE.match(text) and text[0] in "4589" and col > name_col - 3:
                article = ARTICLE_RE.match(text)[1]
            elif col < name_col and PROGRAM_RE.match(text):
                program = text.strip()
        number = sheet.label(row, name_col - 1) if name_col > 1 else ""
        for col, measure, title, year in described:
            value = sheet.num.get((row, col))
            if value is not None:
                records.append(ItemRecord(row, col, None, clean_item(label), number[:20], article, program, measure, title, year, value))
    head = " ".join(sheet.label(r, c) for r, c in sorted(sheet.text) if r < top + 1)[:900]
    return (records, {"head": head, "columns": described, "first": first}) if len(records) >= 4 else None


def institution_header(sheet: Sheet) -> tuple[int, int] | None:
    heads = [
        k for k, v in sheet.text.items()
        if k[0] <= 25 and k[1] <= 5 and INSTITUTION_HEAD_RE.search(squash(v)) and len(v) < 90 and "__" not in v and not COMMUNITY_RE.search(squash(v))
        # a caption of the form («Name of the organisation: ...») stands alone, a header cell has neighbours
        and sum((k[0], c) in sheet.text for c in range(k[1] + 1, sheet.max_col + 1)) >= 1
    ]
    return min(heads) if heads else None


def parse_matrix(sheet: Sheet) -> tuple[list[ItemRecord], dict] | None:
    """Rows are institutions, columns are items x {plan, actual}."""
    found = institution_header(sheet)
    if not found:
        return None
    top, name_col = found
    numbering = None
    for row in range(top + 1, min(top + 12, sheet.max_row)):
        values = [sheet.num[row, c] for c in range(1, sheet.max_col + 1) if (row, c) in sheet.num]
        if len(values) >= 4 and sum(b - a == 1 for a, b in itertools.pairwise(values)) >= 0.7 * (len(values) - 1) and values[0] <= 3:
            numbering = row
            break
    first = (numbering or 0) + 1
    if not numbering:
        first = next((r for r in range(top + 1, sheet.max_row + 1) if _armenian(sheet.text.get((r, name_col), "")) > 3 and sum((r, c) in sheet.num for c in range(name_col + 1, sheet.max_col + 1)) >= 3), 0)
        if not first:
            return None
    rows = [r for r in range(first, sheet.max_row + 1) if _armenian(sheet.text.get((r, name_col), "")) >= 3]
    if len(rows) < 3 or sheet.max_col - name_col < 3:
        return None
    header = sheet.filled(top, (numbering or first) - 1)
    described = []
    for col in range(name_col + 1, sheet.max_col + 1):
        path = [p for p in header_path(header, top, (numbering or first) - 1, col) if not re.fullmatch(r"\W*այդ\s*թվ\s*ո?ւ?\s*մ\W*", p.lower())]
        if not path:
            continue
        measure = measure_of(path)
        if measure in ("percent", "difference"):
            continue
        items = [p for p in path if not re.search(r"ցուցանիշ|^\W*(ծրագիր|փաստ|պլան|հաստատված|ճշտված)\W*\w*\W*$|եռամսյակ|կիսամյակ|ամսվա", p.lower())] or path[:1]
        described.append((col, measure, " > ".join(path)[:300], clean_item(items[-1])))
    if len(described) < 2:
        return None
    records = []
    for row in rows:
        entity = squash(sheet.text[row, name_col])
        for col, measure, title, item in described:
            value = sheet.num.get((row, col))
            if value is not None:
                records.append(ItemRecord(row, col, entity, item, "", None, None, measure, title, None, value))
    head = " ".join(sheet.label(r, c) for r, c in sorted(sheet.text) if r < top)[:900]
    return (records, {"head": head, "columns": described, "first": first}) if records else None
