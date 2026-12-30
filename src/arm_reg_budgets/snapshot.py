"""Portable snapshots: data/arm_reg_budgets.duckdb.zst for the repository, Parquet files of all tables and views for other tools."""

import datetime as dt
import hashlib
import json
import logging
import shutil
import zipfile

import duckdb
import zstandard

from . import config

log = logging.getLogger(__name__)

LEVEL = 19
MANIFEST = config.DATA_DIR / "snapshot.json"


def digest(stream) -> str:
    value = hashlib.sha256()
    for block in iter(lambda: stream.read(1 << 20), b""):
        value.update(block)
    return value.hexdigest()


def compress() -> dict:
    target = config.ZSTD_PATH.with_suffix(".building")
    with config.DUCKDB_PATH.open("rb") as source, target.open("wb") as out:
        zstandard.ZstdCompressor(level=LEVEL, threads=8).copy_stream(source, out, size=config.DUCKDB_PATH.stat().st_size)
    with config.DUCKDB_PATH.open("rb") as source:
        original = digest(source)
    with target.open("rb") as source, zstandard.ZstdDecompressor().stream_reader(source) as reader:
        if digest(reader) != original:
            raise RuntimeError("the compressed copy differs from the database")
    target.replace(config.ZSTD_PATH)
    return {"file": config.ZSTD_PATH.name, "bytes": config.ZSTD_PATH.stat().st_size, "database_bytes": config.DUCKDB_PATH.stat().st_size, "database_sha256": original}


def export_parquet() -> list[dict]:
    if config.PARQUET_DIR.exists():
        shutil.rmtree(config.PARQUET_DIR)
    config.PARQUET_DIR.mkdir(parents=True)
    con = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
    con.execute("SET enable_progress_bar = false")
    out = []
    for name, kind in con.execute("SELECT table_name, table_type FROM information_schema.tables WHERE table_schema = 'main' ORDER BY 1").fetchall():
        path = config.PARQUET_DIR / f"{name}.parquet"
        con.execute(f"COPY (FROM {name}) TO '{path.as_posix()}' (FORMAT parquet, COMPRESSION zstd, ROW_GROUP_SIZE 200000)")
        rows, = con.execute(f"SELECT count(*) FROM {name}").fetchall()[0]
        written, = con.execute(f"SELECT count(*) FROM read_parquet('{path.as_posix()}')").fetchall()[0]
        if rows != written:
            raise RuntimeError(f"{name}: {rows} rows in the database, {written} in Parquet")
        out.append({"name": name, "kind": "view" if kind == "VIEW" else "table", "rows": rows, "bytes": path.stat().st_size})
    con.close()
    return out


def run() -> None:
    manifest = {"created_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "duckdb": duckdb.__version__, "zstd": compress(), "parquet": export_parquet()}
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    config.RELEASE_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(config.RELEASE_DIR / "arm_reg_budgets-parquet.zip", "w", zipfile.ZIP_STORED) as archive:
        for path in sorted(config.PARQUET_DIR.glob("*.parquet")):
            archive.write(path, path.name)
        archive.write(MANIFEST, MANIFEST.name)
    log.info("%s: %.0f MB of %.0f MB; %d Parquet files, %.0f MB", config.ZSTD_PATH.name, manifest["zstd"]["bytes"] / 1e6, manifest["zstd"]["database_bytes"] / 1e6,
             len(manifest["parquet"]), sum(p["bytes"] for p in manifest["parquet"]) / 1e6)


def decompress() -> None:
    if config.DUCKDB_PATH.exists():
        raise SystemExit(f"{config.DUCKDB_PATH.name} exists already, remove it first (make clean)")
    target = config.DUCKDB_PATH.with_suffix(".tmp")
    with config.ZSTD_PATH.open("rb") as source, target.open("wb") as out:
        zstandard.ZstdDecompressor().copy_stream(source, out)
    with target.open("rb") as stream:
        if digest(stream) != json.loads(MANIFEST.read_text(encoding="utf-8"))["zstd"]["database_sha256"]:
            raise RuntimeError("the checksum differs from snapshot.json")
    target.replace(config.DUCKDB_PATH)
    log.info("%s is restored", config.DUCKDB_PATH.name)
