"""Paths and HTTP settings of the project."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PAGES_DIR = RAW_DIR / "pages"
FILES_DIR = RAW_DIR / "files"
MEMBERS_DIR = RAW_DIR / "members"
INTERIM_DIR = DATA_DIR / "interim"
CELLS_DIR = INTERIM_DIR / "cells"
CATALOG_DIR = DATA_DIR / "catalog"
REFERENCE_DIR = DATA_DIR / "reference"
TRANSLATIONS_DIR = DATA_DIR / "translations"
SQL_DIR = ROOT / "sql"
DOCS_DIR = ROOT / "docs"
DUCKDB_PATH = DATA_DIR / "arm_reg_budgets.duckdb"
ZSTD_PATH = DATA_DIR / "arm_reg_budgets.duckdb.zst"
PARQUET_DIR = DATA_DIR / "parquet"
RELEASE_DIR = DATA_DIR / "release"

LANGS = ("hy", "en", "ru")

# a neutral name: nothing about the project or its author is sent to the sites
USER_AGENT = "Mozilla/5.0 (compatible; open-data-collector/1.0)"
HTTP_TIMEOUT = 90
HTTP_RETRIES = 4
# pause between two requests of one worker; every site is read by a small number of workers
HTTP_DELAY = 0.1
WORKERS_PER_SITE = 2

LM_STUDIO_URL = "http://127.0.0.1:1234/v1"
LM_STUDIO_MODEL = "translategemma-12b-it"
