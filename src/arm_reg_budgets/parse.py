"""Step 4: recognise the form of every sheet and turn it into uniform records -> data/interim/parsed/{sheets,values}/*.parquet.

One record is one amount with its position in the source (sheet, row, column). Names of communities and institutions, periods and
duplicates are resolved later, in the build step, when all sheets are known.
"""

import logging
import re
import shutil
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from . import config, people
from .catalog import read_catalog
from .extract import MERGED_DIR, WORKERS, cache_name, source_files
from .parsers import items, lineform, lines, matrix
from .parsers.grid import Sheet, fold, load_sheets, squash
from .parsers.period import parse as parse_period

log = logging.getLogger(__name__)

PARSED_DIR = config.INTERIM_DIR / "parsed"
STATE_KINDS = {"admin_budget", "mtef", "institution_budget"}

SHEET_SCHEMA = pa.schema([
    ("sheet_id", pa.string()), ("file_id", pa.string()), ("document_id", pa.string()), ("sheet_no", pa.int32()), ("sheet_name", pa.string()),
    ("is_visible", pa.bool_()), ("row_count", pa.int32()), ("col_count", pa.int32()), ("number_count", pa.int32()), ("text_count", pa.int32()),
    ("form", pa.string()), ("classification", pa.string()), ("title_hy", pa.string()), ("title_region", pa.string()), ("unit", pa.string()),
    ("period_year", pa.int32()), ("period_months", pa.int32()), ("period_source", pa.string()), ("value_count", pa.int32()),
])
VALUE_SCHEMA = pa.schema([
    ("sheet_id", pa.string()), ("row_no", pa.int32()), ("col_no", pa.int32()), ("entity", pa.string()), ("is_total", pa.bool_()),
    ("line_code", pa.string()), ("article_code", pa.string()), ("program_code", pa.string()), ("item", pa.string()), ("item_no", pa.string()),
    ("measure", pa.string()), ("part", pa.string()), ("column_label", pa.string()), ("column_year", pa.int32()), ("value", pa.float64()),
])

REGION_RE = (
    ("AM-AG", r"արագա[ծձ]ո[տդ]ն"), ("AM-AR", r"արարատ"), ("AM-AV", r"արմավիր"), ("AM-GR", r"գեղարք"), ("AM-KT", r"կոտայ"), ("AM-LO", r"լոռ"),
    ("AM-SH", r"շիրակ"), ("AM-SU", r"սյունի"), ("AM-VD", r"վայո[ցձ]?\s*ձոր"), ("AM-TV", r"տավուշ"),
)
# lists of debtors and staff lists with names: natural persons are not loaded into the database
PERSONAL_RE = re.compile(
    r"հարկատու(ի|ների)\s*(ա\W*ա\W*հ|անվան|անուն)|վարձակալ(ի|ների)\s*(անվան|անուն)|ազգանուն|հայրանուն|խոշոր\s*(\(|պարտավոր|ապառք)|համայնքի և (հարկատու|վարձակալ)|"
    r"ա\s*[.․]\s*ա\s*[.․]\s*հ|անձնագ|անուն\W+ազգ|նպաստառու|շահառու(ի|ների) (անուն|ցանկ)", re.IGNORECASE,
)


def region_of(text: str) -> str | None:
    low = text.lower()
    hits = [(m.start(), code) for code, pattern in REGION_RE for m in re.finditer(pattern + r"\w*\s*մարզ", low)]
    return min(hits)[1] if hits else None


def unit_of(text: str) -> str:
    low = text.lower().replace("․", ".")
    if re.search(r"հազ(ար|\.|\s)\s*(հհ\s*)?դրամ|հազ\s*\.?\s*(հհ)?\s*դր|հազար դր|հազ\.", low):
        return "thousand_amd"
    if re.search(r"մլն|միլիոն", low):
        return "million_amd"
    if re.search(r"[(/]\s*(հհ\s*)?դրամ(ով|ներով)?\s*[)/]", low):
        return "amd"
    return "unknown"


def record(sheet_id: str, row: int, col: int, value: float, **extra) -> dict:
    base = dict.fromkeys(VALUE_SCHEMA.names)
    base.update(sheet_id=sheet_id, row_no=row, col_no=col, value=value, is_total=False, **extra)
    return base


def community_table(sheet: Sheet, sheet_id: str) -> tuple[str, str | None, int, list[dict]] | None:
    found = matrix.find_header(sheet)
    if not found:
        return None
    top, name_col, bottom, first = found
    columns = matrix.columns(sheet, top, name_col, bottom)
    rows = matrix.rows(sheet, name_col, first)
    coded = [c for c in columns if c.code]
    head = squash(sheet.text.get((top, name_col), "")).lower()
    if len(rows) < 2 or not columns:
        return None
    if len(coded) < 3 and not re.search(r"համայնք|բնակավայր|մարզ", head):
        return None
    out = []
    for row, name, total in rows:
        if lines.resolve(name) and not total:
            continue
        for column in columns:
            value = sheet.num.get((row, column.col))
            if value is None or column.measure in ("percent", "difference"):
                continue
            years = re.findall(r"20[0-3]\d", " ".join(column.path))
            out.append(record(
                sheet_id, row, column.col, value, entity=name, line_code=column.code, item=None if column.code else column.label[-400:] or None,
                measure=column.measure, part=column.part, column_label=" > ".join(column.path)[-400:], column_year=int(years[-1]) if years else None,
            ))
            out[-1]["is_total"] = total
    if not out:
        return None
    first_digits = [c.code[0] for c in coded if c.code[0].isdigit()]
    digit = max(set(first_digits), key=first_digits.count) if first_digits else ""
    kind = {"1": "revenue", "2": "functional", "3": "functional", "4": "economic", "5": "economic", "6": "economic", "8": "financing"}.get(digit)
    return ("community_matrix" if len(coded) >= 3 else "community_indicator"), kind, top, out


def read_sheet(sheet: Sheet, kinds: set[str], context: str) -> tuple[dict, list[dict]]:
    """`context` is the title of the document and of its page."""
    sheet_id = f"{sheet.file_id}#{sheet.sheet_no}"
    values: list[dict] = []
    form, kind, head = "other", None, sheet.head_text(14)[:900]
    title_end = 14
    if len(sheet.num) < 3:
        form = "empty" if len(sheet.text) < 5 else "text"
    elif not sheet.visible:
        form = "hidden"
    elif PERSONAL_RE.search(sheet.head_text(16)[:3000]) or PERSONAL_RE.search(context) or people.has_identity(sheet.text.values()):
        form = "personal_data"
    else:
        state_only = kinds and kinds <= STATE_KINDS
        found = community_table(sheet, sheet_id)
        if found:
            form, kind, title_end, values = found
        parsed = None if values else lineform.parse(sheet)
        if parsed:
            records, info = parsed
            low = f"{info['head']} {context}".lower()
            if (info["kind"] != "economic" or "համայնք" in low) and not (state_only and "համայնք" not in low):
                form, kind, head = "community_budget", info["kind"], info["head"]
                title_end = 0
                values = [
                    record(sheet_id, r.row, r.col, r.value, line_code=r.line_code, article_code=r.article_code, item=r.label or None, measure=r.measure, part=r.part, column_year=r.year)
                    for r in records
                ]
        if not values and "mtef" not in kinds:
            transposed = items.parse_matrix(sheet)
            long = None if transposed else items.parse(sheet)
            if transposed or long:
                records, info = transposed or long
                form, head, title_end = ("institution_matrix" if transposed else "item_table"), info["head"], 0
                values = [
                    record(
                        sheet_id, r.row, r.col, r.value, entity=r.entity, article_code=r.article_code, program_code=r.program_code, item=r.item[:500] or None,
                        item_no=r.item_no or None, measure=r.measure, column_label=r.column_label or None, column_year=r.year,
                        part="total",
                    )
                    for r in records
                ]
    if form in ("other", "item_table", "institution_matrix") and (
        people.is_list(sheet.text.values(), sheet.max_row if values else 0) or people.is_staff_list(sheet.text, sheet.num)
    ):
        form, values = "personal_data", []
    for row in values:
        row["item"], row["item_no"] = people.mask_item(row["item"]) if form == "item_table" else people.mask(row["item"]), people.mask(row["item_no"])
    if title_end:
        head = " ".join(squash(sheet.text[k]) for k in sorted(sheet.text) if k[0] <= max(1, title_end - (form.startswith("community"))))[:900]
    period, source = parse_period(head), "heading"
    if not period and (period := parse_period(sheet.name)):
        source = "sheet_name"
    return {
        "sheet_id": sheet_id, "file_id": sheet.file_id, "sheet_no": sheet.sheet_no, "sheet_name": sheet.name, "is_visible": sheet.visible,
        "row_count": sheet.max_row, "col_count": sheet.max_col, "number_count": len(sheet.num), "text_count": len(sheet.text), "form": form,
        "classification": kind, "title_hy": None if form == "personal_data" else people.mask(head), "title_region": region_of(head),
        "unit": unit_of(sheet.head_text(25)[:6000]), "period_year": period.year if period else None, "period_months": period.months if period else None,
        "period_source": source if period else None, "value_count": len(values),
    }, values


def parse_batch(args: tuple[int, list[dict]]) -> tuple[int, int, list[str]]:
    number, batch = args
    sheets, values, errors = [], [], []
    for item in batch:
        key = cache_name(item["file_id"])
        path = config.CELLS_DIR / f"{key}.parquet"
        if not path.exists():
            continue
        for sheet in load_sheets(path, MERGED_DIR / f"{key}.json", item["file_id"]):
            try:
                meta, rows = read_sheet(sheet, set(item["kinds"]), item["context"])
            except Exception as error:  # noqa: BLE001 - one odd sheet must not stop the run
                errors.append(f"{item['file_id']}#{sheet.sheet_no}: {type(error).__name__}: {error}")
                continue
            sheets.append({**meta, "document_id": item["document_id"]})
            values.extend(rows)
    if sheets:
        pq.write_table(pa.Table.from_pylist(sheets, SHEET_SCHEMA), PARSED_DIR / "sheets" / f"{number:05d}.parquet", compression="zstd")
    if values:
        pq.write_table(pa.Table.from_pylist(values, VALUE_SCHEMA), PARSED_DIR / "values" / f"{number:05d}.parquet", compression="zstd")
    return len(sheets), len(values), errors


def with_context(files: list[dict]) -> list[dict]:
    documents = {d["document_id"]: d for d in read_catalog("documents")["documents"]}
    out = []
    for item in files:
        doc = documents.get(item["document_id"])
        if not doc:
            continue
        kinds = sorted({link["kind"] for link in doc["links"]})
        out.append({**item, "kinds": kinds, "context": squash(f"{doc['title_hy']} | {doc['page_title']} | {item['member_name'] or ''}")})
    return out


def run() -> None:
    if PARSED_DIR.exists():
        shutil.rmtree(PARSED_DIR)
    for name in ("sheets", "values"):
        (PARSED_DIR / name).mkdir(parents=True, exist_ok=True)
    files = with_context(source_files())
    batches = [(i, files[i * 25: (i + 1) * 25]) for i in range((len(files) + 24) // 25)]
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        results = list(pool.map(parse_batch, batches))
    errors = [e for r in results for e in r[2]]
    log.info("%d files: %d sheets, %d values, %d errors", len(files), sum(r[0] for r in results), sum(r[1] for r in results), len(errors))
    for text in errors[:20]:
        log.warning("%s", text)


def sheet_key(text: str) -> str:
    return fold(Path(text).stem)
