"""Step 3: read the cells of every table file into a uniform cache (data/interim/cells/<file_id>.parquet).

One row per non-empty cell: sheet_no, sheet_name, sheet_visible, row_no, col_no, value_num, value_text (Unicode), is_legacy_encoding.
The rows of merged ranges and the text of PDF pages are stored next to them (merged/, text/).

XLS, XLSX, XLSB, ODS -> calamine; XML Spreadsheet 2003 -> lxml; DOC, RTF -> LibreOffice -> DOCX; DOCX -> tables; PDF -> tables rebuilt from the text layer.
"""

import io
import json
import logging
import os
import re
import shutil
import subprocess
import tempfile
import warnings
import zipfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from . import config
from .catalog import read_catalog, write_json
from .fetch import format_of
from .parsers.armscii import is_legacy, to_unicode
from .parsers.grid import to_number

log = logging.getLogger(__name__)

MERGED_DIR = config.INTERIM_DIR / "merged"
TEXT_DIR = config.INTERIM_DIR / "text"
DOCX_DIR = config.INTERIM_DIR / "docx"
SHEET_FORMATS = {"xls", "xlsx", "xlsb", "ods"}
CELL_SCHEMA = pa.schema([
    ("sheet_no", pa.int32()), ("sheet_name", pa.string()), ("sheet_visible", pa.bool_()), ("row_no", pa.int32()), ("col_no", pa.int32()),
    ("value_num", pa.float64()), ("value_text", pa.string()), ("is_legacy_encoding", pa.bool_()),
])
# the pipeline runs on a desktop computer: half of the logical processors, never more than 12
WORKERS = min(12, max(2, (os.cpu_count() or 4) // 2))


def clean(text: str) -> str:
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\u200b\ufeff]", "", text.replace("\xa0", " "))
    return re.sub(r"[ \t]+", " ", re.sub(r"\s*\n\s*", "\n", text)).strip()


def source_files() -> list[dict]:
    """Downloaded documents and archive members as one list of files to read."""
    files = read_catalog("files")["files"]
    members = read_catalog("members")["members"]
    out = [
        {"file_id": f["document_id"], "document_id": f["document_id"], "member_name": None, **{k: f[k] for k in ("local_path", "bytes", "sha256", "format")}}
        for f in files if f["http_status"] == 200
    ]
    out += [{k: m[k] for k in ("file_id", "document_id", "member_name", "local_path", "bytes", "sha256", "format")} for m in members]
    return out


def cache_name(file_id: str) -> str:
    return file_id.replace("/", "__")


def read_workbook(path: Path) -> tuple[list[dict], list[dict]]:
    import python_calamine as calamine

    cells, merged = [], []
    # by content, not by name: some .xls files are really XLSX
    book = calamine.CalamineWorkbook.from_filelike(io.BytesIO(path.read_bytes()))
    for number, meta in enumerate(book.sheets_metadata, 1):
        if "WorkSheet" not in str(meta.typ):
            continue
        visible = "Visible" in str(meta.visible)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            sheet = book.get_sheet_by_index(number - 1)
            try:
                ranges = sheet.merged_cell_ranges or []
            except calamine.CalamineError:
                ranges = []
        name = to_unicode(meta.name)
        for (r1, c1), (r2, c2) in ranges:
            merged.append({"sheet_no": number, "r1": r1 + 1, "c1": c1 + 1, "r2": r2 + 1, "c2": c2 + 1})
        if sheet.total_height * sheet.total_width > 20_000_000:
            log.warning("%s, sheet %s: %d x %d cells, skipped", path.name, name, sheet.total_height, sheet.total_width)
            continue
        for r, row in enumerate(sheet.to_python(skip_empty_area=False), 1):
            for c, value in enumerate(row, 1):
                if value is None or value == "":
                    continue
                item = {"sheet_no": number, "sheet_name": name, "sheet_visible": visible, "row_no": r, "col_no": c, "value_num": None, "value_text": None, "is_legacy_encoding": False}
                if isinstance(value, bool):
                    item["value_text"] = str(value).upper()
                elif isinstance(value, (int, float)):
                    item["value_num"] = float(value)
                else:
                    text = clean(str(value))
                    if not text:
                        continue
                    item["is_legacy_encoding"] = is_legacy(text)
                    item["value_text"] = to_unicode(text)
                cells.append(item)
    return cells, merged


def read_xml_workbook(path: Path) -> tuple[list[dict], list[dict]]:
    """«XML Spreadsheet 2003»: accounting programs save it with the extension .xls."""
    from lxml import etree

    ss = "{urn:schemas-microsoft-com:office:spreadsheet}"
    excel = "{urn:schemas-microsoft-com:office:excel}"
    root = etree.fromstring(path.read_bytes().lstrip(), etree.XMLParser(resolve_entities=False, no_network=True, recover=True, huge_tree=True))
    cells, merged = [], []
    for number, sheet in enumerate(root.iterfind(f"{ss}Worksheet"), 1):
        name = to_unicode(sheet.get(f"{ss}Name") or str(number))
        visible = sheet.findtext(f"{excel}WorksheetOptions/{excel}Visible") is None
        r = 0
        for row in sheet.iterfind(f"{ss}Table/{ss}Row"):
            r = int(row.get(f"{ss}Index") or r + 1)
            c = 0
            for cell in row.iterfind(f"{ss}Cell"):
                c = int(cell.get(f"{ss}Index") or c + 1)
                across, down = int(cell.get(f"{ss}MergeAcross") or 0), int(cell.get(f"{ss}MergeDown") or 0)
                if across or down:
                    merged.append({"sheet_no": number, "r1": r, "c1": c, "r2": r + down, "c2": c + across})
                data = cell.find(f"{ss}Data")
                text = clean("".join(data.itertext())) if data is not None else ""
                if text:
                    item = {"sheet_no": number, "sheet_name": name, "sheet_visible": visible, "row_no": r, "col_no": c, "value_num": None, "value_text": None, "is_legacy_encoding": False}
                    if data.get(f"{ss}Type") == "Number":
                        item["value_num"] = float(text)
                    else:
                        item.update(value_text=to_unicode(text), is_legacy_encoding=is_legacy(text))
                    cells.append(item)
                c += across
            r += int(row.get(f"{ss}Span") or 0)
    return cells, merged


def table_cells(tables: list[tuple[str, list[list[str | None]]]]) -> list[dict]:
    cells = []
    for number, (name, rows) in enumerate(tables, 1):
        for r, row in enumerate(rows, 1):
            for c, value in enumerate(row, 1):
                text = clean(value or "")
                if not text:
                    continue
                converted = to_unicode(text)
                num = to_number(converted.replace("\n", ""))
                cells.append({
                    "sheet_no": number, "sheet_name": name, "sheet_visible": True, "row_no": r, "col_no": c, "value_num": num,
                    "value_text": None if num is not None and not re.match(r"^0\d", converted) else converted, "is_legacy_encoding": converted != text,
                })
    return cells


def read_docx(path: Path) -> tuple[list[dict], str]:
    from lxml import etree

    w = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with zipfile.ZipFile(path) as archive:
        root = etree.fromstring(archive.read("word/document.xml"), etree.XMLParser(resolve_entities=False, huge_tree=True))

    def text_of(node) -> str:
        parts = []
        for paragraph in node.iter(f"{w}p"):
            parts.append("".join(t.text or "" for t in paragraph.iter(f"{w}t")))
        return "\n".join(parts)

    tables = []
    for number, table in enumerate(root.iter(f"{w}tbl"), 1):
        rows = []
        for row in table.findall(f"{w}tr"):
            cells = []
            for cell in row.findall(f"{w}tc"):
                span = cell.find(f"{w}tcPr/{w}gridSpan")
                cells.append(text_of(cell))
                cells.extend([None] * (int(span.get(f"{w}val")) - 1 if span is not None else 0))
            rows.append(cells)
        tables.append((f"table {number}", rows))
    return table_cells(tables), to_unicode(clean(text_of(root)))


def soffice() -> str | None:
    if found := shutil.which("soffice"):
        return found
    default = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "LibreOffice" / "program" / "soffice.exe"
    return str(default) if default.exists() else None


def convert_batch(batch: list[tuple[str, str]], limit: int = 60) -> None:
    """Convert DOC and RTF files to data/interim/docx with one start of LibreOffice in a private profile."""
    tool = soffice()
    if not tool:
        raise RuntimeError("LibreOffice is required for DOC and RTF files")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        sources = []
        for key, local_path in batch:
            source = Path(folder) / f"{key}{Path(local_path).suffix}"
            shutil.copyfile(config.ROOT / local_path, source)
            sources.append(str(source))
        profile = (Path(folder) / "profile").as_uri()
        try:
            subprocess.run(
                [tool, f"-env:UserInstallation={profile}", "--headless", "--norestore", "--convert-to", "docx", "--outdir", str(DOCX_DIR), *sources],
                capture_output=True, timeout=limit + 4 * len(sources), check=False, stdin=subprocess.DEVNULL,
            )
        except subprocess.TimeoutExpired:
            log.warning("LibreOffice timed out on a batch of %d files", len(sources))


def convert_office(files: list[dict]) -> None:
    def ready(key: str) -> bool:
        return (DOCX_DIR / f"{key}.docx").exists() or (DOCX_DIR / f"{key}.failed").exists()

    pending = [(cache_name(f["file_id"]), f["local_path"]) for f in files if not ready(cache_name(f["file_id"]))]
    batches = [pending[i:i + 10] for i in range(0, len(pending), 10)]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(convert_batch, batches))
    # a damaged file can stop its batch: the files left behind are tried one by one, the hopeless ones are remembered
    left = [item for item in pending if not ready(item[0])]
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(convert_batch, [[item] for item in left]))
    for key, _ in left:
        if not ready(key):
            (DOCX_DIR / f"{key}.failed").touch()


def read_pdf(path: Path) -> tuple[list[dict], str, dict]:
    import pymupdf

    pymupdf.TOOLS.mupdf_display_errors(False)
    tables, texts, letters, armenian = [], [], 0, 0
    with pymupdf.open(path) as document:
        pages = len(document)
        for number, page in enumerate(document, 1):
            text = to_unicode(page.get_text())
            texts.append(text)
            letters += sum(ch.isalpha() for ch in text)
            armenian += len(re.findall(r"[Ա-և]", text))
            if len(text) < 60 or number > 150:
                continue
            # only ruled tables: a borderless guess would invent columns; the layout model is slow and drops real tables
            for index, table in enumerate(page.find_tables(strategy="lines", use_layout=False).tables, 1):
                rows = table.extract()
                if len(rows[0]) < 2 or (len(rows) < 2 and not tables):
                    continue
                # a form continues on the next page as a separate table of the same width
                if index == 1 and tables and len(tables[-1][2][0]) == len(rows[0]) and tables[-1][1] == number - 1:
                    first = tables[-1][0].split()[1].split("-")[0]
                    tables[-1] = (f"pages {first}-{number}", number, tables[-1][2] + rows)
                else:
                    tables.append((f"page {number} table {index}", number, rows))
    share = armenian / letters if letters else 0
    layer = "none" if letters < 100 * max(1, pages) * 0.3 else "armenian" if share > 0.6 else "garbled"
    return (table_cells([(name, rows) for name, _, rows in tables]) if layer == "armenian" else []), "\f".join(texts), {"pages": pages, "text_layer": layer}


def extract_one(item: dict) -> dict:
    key = cache_name(item["file_id"])
    target, info_path = config.CELLS_DIR / f"{key}.parquet", config.INTERIM_DIR / "info" / f"{key}.json"
    if info_path.exists():
        info = json.loads(info_path.read_text(encoding="utf-8"))
        if info["sha256"] == item["sha256"] and info["status"] not in ("error", "skipped"):
            return info
    info = {"file_id": item["file_id"], "sha256": item["sha256"], "status": "ok", "cells": 0, "sheets": 0, "pages": None, "text_layer": None, "error": None}
    path = config.ROOT / item["local_path"]
    kind = format_of(path) if item["format"] == "html" else item["format"]
    cells: list[dict] = []
    merged: list[dict] = []
    text = None
    try:
        if kind in SHEET_FORMATS:
            cells, merged = read_workbook(path)
        elif kind == "xml_spreadsheet":
            cells, merged = read_xml_workbook(path)
        elif kind == "docx":
            cells, text = read_docx(path)
        elif kind in ("doc", "rtf"):
            converted = DOCX_DIR / f"{key}.docx"
            if not converted.exists():
                raise RuntimeError("LibreOffice produced no output")
            cells, text = read_docx(converted)
        elif kind == "pdf":
            cells, text, extra = read_pdf(path)
            info.update(extra)
        else:
            info["status"] = "archive" if kind in ("zip", "rar", "7z") else "skipped"
    except Exception as error:  # noqa: BLE001 - a damaged file is recorded, the run goes on
        info.update(status="error", error=f"{type(error).__name__}: {error}"[:300])
    info.update(cells=len(cells), sheets=len({c["sheet_no"] for c in cells}))
    if cells:
        pq.write_table(pa.Table.from_pylist(cells, CELL_SCHEMA), target, compression="zstd")
    if merged:
        (MERGED_DIR / f"{key}.json").write_text(json.dumps(merged), encoding="utf-8")
    if text:
        (TEXT_DIR / f"{key}.txt").write_text(text, encoding="utf-8", newline="\n")
    info_path.write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
    return info


def run() -> None:
    for folder in (config.CELLS_DIR, MERGED_DIR, TEXT_DIR, DOCX_DIR, config.INTERIM_DIR / "info"):
        folder.mkdir(parents=True, exist_ok=True)
    files = source_files()
    done = {path.stem for path in DOCX_DIR.glob("*.*") if path.suffix in (".docx", ".failed")}
    office = [f for f in files if f["format"] in ("doc", "rtf") and cache_name(f["file_id"]) not in done]
    if office:
        log.info("%d Word files to convert", len(office))
        convert_office(office)
    with ProcessPoolExecutor(max_workers=WORKERS) as pool:
        infos = list(pool.map(extract_one, files, chunksize=8))
    infos.sort(key=lambda i: i["file_id"])
    write_json(config.CATALOG_DIR / "extraction.json", {"files": infos})
    bad = [i for i in infos if i["status"] == "error"]
    log.info("%d files, %d cells, %d errors", len(infos), sum(i["cells"] for i in infos), len(bad))
    for info in bad[:20]:
        log.warning("%s: %s", info["file_id"], info["error"])
