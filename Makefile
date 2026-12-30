# Works on Windows (Git Bash, PowerShell, cmd with GNU Make) and Linux/macOS.
VENV ?= .venv
ifeq ($(OS),Windows_NT)
VENV_BIN := $(VENV)/Scripts
VENV_PY := $(VENV_BIN)/python.exe
JUPYTER := $(VENV_BIN)/jupyter.exe
SYSTEM_PY := python
else
VENV_BIN := $(VENV)/bin
VENV_PY := $(VENV_BIN)/python
JUPYTER := $(VENV_BIN)/jupyter
SYSTEM_PY := python3
endif
PY ?= $(if $(wildcard $(VENV_PY)),$(VENV_PY),$(SYSTEM_PY))
UV ?= uv
export PYTHONPATH := src
export PYTHONUTF8 := 1
RUN = $(PY) -m arm_reg_budgets
# LANG is also a system variable (en_US.UTF-8): anything but en, hy, ru means en
NOTEBOOK_LANG := $(if $(filter en hy ru,$(LANG)),$(LANG),en)

.PHONY: help install all update catalog fetch extract parse resolve build translate docs notebooks-generate notebook lab snapshot decompress qc test lint clean

help:
	@echo make install     create $(VENV) and install the package with uv
	@echo make decompress  restore data/arm_reg_budgets.duckdb from the compressed copy in the repository
	@echo make lab         open the notebook in JupyterLab, LANG=en, hy or ru
	@echo make notebook    execute the three notebooks and save the outputs
	@echo make all         everything from the sites to the snapshot
	@echo make update      the same without the crawl, from the files in data/raw
	@echo make catalog     crawl the ten sites, write data/catalog
	@echo make fetch       download the documents, unpack the archives
	@echo make extract     read cells and text of all files
	@echo make parse       recognise the forms of the sheets
	@echo make resolve     find the marz, period, community and institution of every sheet
	@echo make build       build the database and run the checks
	@echo make translate   translate new labels with the local LM Studio server
	@echo make docs        write the generated documentation
	@echo make snapshot    compress the database, export Parquet
	@echo make qc          show the results of the checks
	@echo make test lint   run the tests and ruff
	@echo make clean       delete the working database, the compressed copy stays

install:
	$(UV) venv --allow-existing --python 3.12 $(VENV)
	$(UV) pip install --python $(VENV_PY) -e ".[dev,notebook]"

all: catalog fetch update

update: extract parse resolve build translate
	$(RUN) build
	$(RUN) docs
	$(PY) scripts/run_notebook.py
	$(RUN) snapshot

catalog fetch extract parse resolve build translate docs snapshot decompress qc:
	$(RUN) $@

notebooks-generate:
	$(PY) scripts/generate_notebooks.py

notebook:
	$(PY) scripts/run_notebook.py

lab:
	$(JUPYTER) trust docs/$(NOTEBOOK_LANG)/examples.ipynb
	$(JUPYTER) lab --config scripts/jupyter_lab_config.py docs/$(NOTEBOOK_LANG)/examples.ipynb

test:
	$(PY) -m pytest -q

lint:
	$(PY) -m ruff check src scripts tests

clean:
	$(PY) -c "import pathlib; [p.unlink(missing_ok=True) for n in ('arm_reg_budgets.duckdb', 'arm_reg_budgets.duckdb.wal', 'arm_reg_budgets.tmp') for p in [pathlib.Path('data') / n]]"
