"""Step 2: download the documents of the catalogue and unpack the archives.

data/raw/files/<site>/<document_id>.<ext>          downloaded documents
data/raw/members/<document_id>/<n>.<ext>           members of ZIP / RAR / 7z archives (numbered; the original names are in the manifest)
data/catalog/files.json                            one record per document: status, size, SHA-256, detected format
data/catalog/members.json                          one record per archive member

A file that is already on disk is not requested again: delete it (or its record) to refresh it.
"""

import datetime as dt
import hashlib
import json
import logging
import os
import shutil
import subprocess
import tempfile
import zipfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from email.utils import parsedate_to_datetime
from pathlib import Path

import requests

from . import config, http
from .catalog import read_catalog, write_json
from .parsers.period import years_of

log = logging.getLogger(__name__)

MAX_FILE_BYTES = 400 * 1024 * 1024
MAX_MEMBER_BYTES = 200 * 1024 * 1024
MAX_MEMBERS = 3000


def detect_format(head: bytes, names: list[str] | None = None) -> str:
    """Format by content: the extension on the sites is not always right."""
    if head[:4] == b"%PDF" or b"%PDF" in head[:1024]:
        return "pdf"
    if head[:4] == b"Rar!":
        return "rar"
    if head[:6] == b"7z\xbc\xaf\x27\x1c":
        return "7z"
    if head[:8] == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1":
        return "ole"
    if head[:2] == b"PK":
        names = names or []
        if any(n.startswith("xl/") for n in names):
            return "xlsx"
        if any(n.startswith("word/") for n in names):
            return "docx"
        return "zip"
    if head[:3] == b"\xff\xd8\xff":
        return "jpg"
    if head[:4] == b"\x89PNG":
        return "png"
    if head[:5] == b"{\\rtf":
        return "rtf"
    if head.lstrip(b"\xef\xbb\xbf \r\n\t")[:1] == b"<":
        return "xml_spreadsheet" if b"urn:schemas-microsoft-com:office:spreadsheet" in head else "html"
    return "unknown"


def format_of(path: Path) -> str:
    with path.open("rb") as stream:
        head = stream.read(4096)
    names = None
    if head[:2] == b"PK":
        try:
            with zipfile.ZipFile(path) as archive:
                names = archive.namelist()
        except zipfile.BadZipFile:
            return "zip-broken"
    kind = detect_format(head, names)
    if kind == "ole":
        data = path.read_bytes()
        if "WordDocument".encode("utf-16-le") in data:
            return "doc"
        if "Workbook".encode("utf-16-le") in data or "Book".encode("utf-16-le") in data:
            return "xls"
    return kind


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while block := stream.read(1 << 20):
            digest.update(block)
    return digest.hexdigest()


def download(url: str, path: Path) -> int:
    """Save the document; returns the HTTP status. A connection that breaks in the middle of a file is tried again."""
    part = path.with_suffix(path.suffix + ".part")
    for attempt in range(1, config.HTTP_RETRIES + 1):
        with http.get(url, stream=True) as response:
            if response.status_code != 200:
                return response.status_code
            size = 0
            try:
                with part.open("wb") as stream:
                    for block in response.iter_content(1 << 18):
                        size += len(block)
                        if size > MAX_FILE_BYTES:
                            raise RuntimeError("file is larger than the limit")
                        stream.write(block)
            except requests.RequestException as error:
                if attempt == config.HTTP_RETRIES:
                    raise
                log.warning("%s: %s, retry %d", url, error, attempt)
                continue
        part.replace(path)
        return 200
    raise RuntimeError("no attempts left")


def fetch_one(doc: dict) -> dict:
    path = config.FILES_DIR / doc["site"] / f"{doc['document_id']}.{doc['extension']}"
    record = {"document_id": doc["document_id"], "url": doc["url"], "local_path": None, "http_status": None, "bytes": None, "sha256": None, "format": None, "error": None}
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            record["http_status"] = download(doc["url"], path)
        except Exception as error:  # noqa: BLE001 - one bad file must not stop the collection
            log.warning("%s: %s", doc["url"], error)
            record["error"] = str(error)[:300]
        if not path.exists():
            return record
    record.update(http_status=200, local_path=path.relative_to(config.ROOT).as_posix(), bytes=path.stat().st_size, sha256=sha256(path), format=format_of(path))
    return record


def seven_zip() -> str | None:
    for name in ("7z", "7zz", "7za"):
        if found := shutil.which(name):
            return found
    default = Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "7-Zip" / "7z.exe"
    return str(default) if default.exists() else None


def _zip_name(info: zipfile.ZipInfo) -> str:
    if info.flag_bits & 0x800:
        return info.filename
    raw = info.filename.encode("cp437", "replace")
    for encoding in ("utf-8", "cp866"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return info.filename


def _zip_readable(path: Path) -> bool:
    """Some old archives have different names in the directory and in the member headers: zipfile refuses them, 7-Zip does not."""
    try:
        with zipfile.ZipFile(path) as stream:
            for info in stream.infolist():
                stream.open(info).close()
    except (zipfile.BadZipFile, NotImplementedError, RuntimeError):
        return False
    return True


def unpack(archive: Path, target: Path, depth: int = 0) -> list[tuple[str, Path]]:
    """Members of an archive as (original name, file). Files get numbers instead of names, so no path can escape `target`."""
    out: list[tuple[str, Path]] = []
    kind = format_of(archive)

    def store(name: str, source, size: int) -> None:
        suffix = Path(name).suffix.lower()[:6]
        path = target / f"{len(out) + 1:04d}{suffix}"
        with path.open("wb") as stream:
            shutil.copyfileobj(source, stream, 1 << 20)
        out.append((name, path))

    target.mkdir(parents=True, exist_ok=True)
    if kind == "zip" and _zip_readable(archive):
        with zipfile.ZipFile(archive) as stream:
            for info in stream.infolist()[:MAX_MEMBERS]:
                if info.is_dir() or info.file_size > MAX_MEMBER_BYTES or Path(info.filename).name.startswith(("~$", ".", "Thumbs")):
                    continue
                with stream.open(info) as source:
                    store(_zip_name(info), source, info.file_size)
    elif kind in ("zip", "rar", "7z"):
        tool = seven_zip()
        if not tool:
            raise RuntimeError("7-Zip is required for this archive")
        with tempfile.TemporaryDirectory() as folder:
            done = subprocess.run([tool, "x", "-y", "-bd", f"-o{folder}", str(archive)], check=False, capture_output=True, timeout=300, stdin=subprocess.DEVNULL)
            for path in sorted(Path(folder).rglob("*"))[:MAX_MEMBERS]:
                if path.is_file() and not path.is_symlink() and path.stat().st_size <= MAX_MEMBER_BYTES and not path.name.startswith(("~$", ".", "Thumbs")):
                    with path.open("rb") as source:
                        store(path.relative_to(folder).as_posix(), source, path.stat().st_size)
            if done.returncode > 1 and not out:
                raise RuntimeError(done.stderr.decode("utf-8", "replace")[:200])
    if depth < 3:
        for name, path in list(out):
            if format_of(path) in ("zip", "rar", "7z"):
                inner = unpack(path, target / path.stem, depth + 1)
                out.extend((f"{name}/{inner_name}", inner_path) for inner_name, inner_path in inner)
    return out


def unpack_document(record: dict) -> tuple[list[dict], str | None]:
    target = config.MEMBERS_DIR / record["document_id"]
    manifest = target / "manifest.json"
    if manifest.exists():
        return json.loads(manifest.read_text(encoding="utf-8")), None
    try:
        members = unpack(config.ROOT / record["local_path"], target)
    except Exception as error:  # noqa: BLE001
        log.warning("%s: %s", record["local_path"], error)
        return [], str(error)[:300]
    rows = [
        {
            "file_id": f"{record['document_id']}/{index:04d}", "document_id": record["document_id"], "member_name": name,
            "local_path": path.relative_to(config.ROOT).as_posix(), "bytes": path.stat().st_size, "sha256": sha256(path), "format": format_of(path),
        }
        for index, (name, path) in enumerate(members, 1)
    ]
    write_json(manifest, rows)
    return rows, None


def server_dates(documents: list[dict]) -> dict[str, str]:
    """Date of the file on the server for reports without a year in the title: «2020-11-10»."""
    path = config.CATALOG_DIR / "server_dates.json"
    known = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    wanted = [d for d in documents if d["kind"] == "report" and d["document_id"] not in known and not years_of(f"{d['title_hy']} {d['page_title']}")]

    def one(doc: dict) -> str | None:
        stamp = http.head(doc["url"]).headers.get("Last-Modified")
        return parsedate_to_datetime(stamp).date().isoformat() if stamp else None

    with ThreadPoolExecutor(max_workers=config.WORKERS_PER_SITE) as pool:
        for doc, date in zip(wanted, pool.map(one, wanted)):
            if date:
                known[doc["document_id"]] = date
    path.write_text(json.dumps(dict(sorted(known.items())), indent=0) + "\n", encoding="utf-8", newline="\n")
    return known


def run() -> None:
    documents = read_catalog("documents")["documents"]
    wanted = [doc for doc in documents if doc["in_scope"]]
    server_dates(wanted)
    by_site = defaultdict(list)
    for doc in wanted:
        by_site[doc["site"]].append(doc)
    # each site is read by its own small pool: the total speed grows, the load of one site does not
    pools = [ThreadPoolExecutor(max_workers=config.WORKERS_PER_SITE) for _ in by_site]
    jobs = [pool.submit(fetch_one, doc) for pool, docs in zip(pools, by_site.values()) for doc in docs]
    records = []
    for number, job in enumerate(jobs, 1):
        records.append(job.result())
        if number % 500 == 0:
            log.info("%d of %d documents", number, len(jobs))
    for pool in pools:
        pool.shutdown()
    archives = [r for r in records if r["format"] in ("zip", "rar", "7z")]
    with ThreadPoolExecutor(max_workers=6) as pool:
        unpacked = list(pool.map(unpack_document, archives))
    for record, (_, error) in zip(archives, unpacked):
        if error:
            record["error"] = error
    members = [row for rows, _ in unpacked for row in rows]
    stamp = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    records.sort(key=lambda r: r["document_id"])
    members.sort(key=lambda r: r["file_id"])
    write_json(config.CATALOG_DIR / "files.json", {"collected_at": stamp, "files": records})
    write_json(config.CATALOG_DIR / "members.json", {"collected_at": stamp, "members": members})
    ok = [r for r in records if r["http_status"] == 200]
    log.info(
        "%d documents: %d downloaded (%.0f MB), %d dead links, %d errors; %d archive members",
        len(records), len(ok), sum(r["bytes"] for r in ok) / 1e6, sum(r["http_status"] == 404 for r in records),
        sum(bool(r["error"]) for r in records), len(members),
    )
