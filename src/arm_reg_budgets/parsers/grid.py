"""A worksheet restored from the extraction cache: cells, merged ranges, helpers used by every parser."""

import json
import re
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

import pyarrow.parquet as pq

SPACED_RE = re.compile(r"(?<!\S)(?:\S ){3,}\S(?!\S)")


def squash(text: str | None) -> str:
    """One line, single spaces, letter-spaced headings joined: ``Հ Ա Շ Վ Ե Տ`` -> ``ՀԱՇՎԵՏ``."""
    text = re.sub(r"\s+", " ", (text or "").replace("\xa0", " ")).strip()
    return SPACED_RE.sub(lambda m: m.group().replace(" ", ""), text)


def fold(text: str | None) -> str:
    """Key for comparing labels: lower case, ``և``/``եւ`` unified, only letters and digits."""
    text = squash(text).lower().replace("եւ", "և").replace("ﬓ", "մն")
    return re.sub(r"[^0-9a-zа-яёա-ֆև]+", "", text)


NUMBER_RE = re.compile(r"^[-–−(]?\s*\d{1,3}(?:[ \u202f\xa0,]\d{3})*(?:[.,]\d+)?\)?%?$|^[-–−(]?\d+(?:[.,]\d+)?\)?%?$")


def to_number(text: str) -> float | None:
    """Number written as text (PDF, DOCX, text cells of a workbook): spaces group thousands, a comma before 1-2 or 4+ digits is a decimal mark."""
    text = text.strip()
    if not NUMBER_RE.match(text):
        return None
    negative = text[0] in "-–−("
    body = re.sub(r"[^\d.,]", "", text)
    if body.count(",") and body.count("."):
        body = body.replace(",", "")
    elif body.count(",") == 1 and len(body.split(",")[1]) != 3:
        body = body.replace(",", ".")
    else:
        body = body.replace(",", "")
    if body.count(".") > 1:
        return None
    try:
        return -float(body) if negative else float(body)
    except ValueError:
        return None


@dataclass
class Sheet:
    file_id: str
    sheet_no: int
    name: str
    visible: bool
    num: dict = field(default_factory=dict)
    text: dict = field(default_factory=dict)
    merged: list = field(default_factory=list)
    max_row: int = 0
    max_col: int = 0

    def label(self, row: int, col: int) -> str:
        """Text of a cell; a numeric cell gives its number without a trailing .0."""
        if (row, col) in self.text:
            return squash(self.text[row, col])
        value = self.num.get((row, col))
        return "" if value is None else f"{value:.10g}"

    def filled(self, top: int, bottom: int) -> dict:
        """Labels of the header rows with merged ranges spread over all their cells."""
        out = {(r, c): self.label(r, c) for r, c in list(self.text) + list(self.num) if top <= r <= bottom}
        for r1, c1, r2, c2 in self.merged:
            if r2 < top or r1 > bottom:
                continue
            value = self.label(r1, c1)
            if value:
                for r in range(max(r1, top), min(r2, bottom) + 1):
                    for c in range(c1, min(c2, self.max_col) + 1):
                        out[r, c] = value
        return out

    def head_text(self, rows: int = 12) -> str:
        return " ".join(squash(self.text[k]) for k in sorted(self.text) if k[0] <= rows)


def load_sheets(cells_path: Path, merged_path: Path, file_id: str) -> list[Sheet]:
    if not cells_path.exists():
        return []
    table = pq.read_table(cells_path).to_pydict()
    sheets: dict[int, Sheet] = {}
    for no, name, visible, r, c, num, text in zip(*(table[k] for k in ("sheet_no", "sheet_name", "sheet_visible", "row_no", "col_no", "value_num", "value_text"))):
        sheet = sheets.get(no)
        if sheet is None:
            sheet = sheets[no] = Sheet(file_id, no, name, visible)
        if num is not None:
            sheet.num[r, c] = num
        if text is not None:
            sheet.text[r, c] = text
            # numbers typed as text; codes such as 01 stay text only
            if num is None and len(text) < 20 and not re.match(r"0\d", text) and (typed := to_number(text)) is not None:
                sheet.num[r, c] = typed
        sheet.max_row, sheet.max_col = max(sheet.max_row, r), max(sheet.max_col, c)
    if merged_path.exists():
        ranges = defaultdict(list)
        for item in json.loads(merged_path.read_text(encoding="utf-8")):
            ranges[item["sheet_no"]].append((item["r1"], item["c1"], item["r2"], item["c2"]))
        for no, sheet in sheets.items():
            sheet.merged = ranges.get(no, [])
    return [sheets[k] for k in sorted(sheets)]
