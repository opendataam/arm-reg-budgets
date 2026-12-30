# Budgets of the marzes and communities of Armenia

**English** | [Հայերեն](README.hy.md) | [Русский](README.ru.md)

What the ten regional administrations (marzes) of Armenia publish about money, collected into one [DuckDB](https://duckdb.org/) database with names in Armenian, English and Russian:

- monthly and annual reports on the revenue and expenditure of every community;
- approved budgets of communities;
- staff, wages, debts and kindergartens of communities;
- estimates and financial reports of schools, health centres and museums;
- budgets, budget requests and reports of the administrations themselves.

The sources are the official sites of the marzes on `mtad.am`. They publish only in Armenian, mostly Excel files of many different forms. Yerevan is not a marz and is not covered.

<!-- begin:counts -->

State of the sites on 2026-12-29: **32 812** links to documents, **9 952** of them financial. **9 094** were downloaded, **858** links on the sites are dead. With the contents of archives this makes **23 045** files and **48 921** sheets, from which **4 399 707** figures were loaded.

<!-- end:counts -->

<!-- begin:datasets -->

| Dataset | Tables | Figures | Years | Marzes |
|---|---|---:|---|---:|
| Execution of community budgets | `fact_community_execution` | 2 483 222 | 2012–2026 | 10 |
| Approved community budgets | `fact_community_budget` | 412 806 | 2016–2026 | 10 |
| Staff, wages, debts, kindergartens | `fact_community_indicator` | 217 994 | 2012–2026 | 10 |
| Schools and other institutions | `fact_institution_budget` | 1 241 019 | 2012–2026 | 9 |
| Administrations of the marzes | `fact_region_budget` | 43 658 | 2014–2027 | 9 |

<!-- end:datasets -->

## Quick start

You need Python 3.10+, [uv](https://docs.astral.sh/uv/) and GNU Make. The commands are the same on Windows, Linux and macOS.

```bash
make install        # environment in .venv
make decompress     # data/arm_reg_budgets.duckdb from the compressed copy
make lab LANG=en    # notebook with examples in JupyterLab, LANG=en, hy or ru
```

A first query:

```sql
-- revenue of all communities of a marz by year, billion AMD
SELECT region_en, fiscal_year, sum(revenue_actual) / 1e6 AS revenue_bn
FROM v_community_summary
WHERE revenue_months = 12
GROUP BY ALL ORDER BY 1, 2;
```

## Three things to know before you use the numbers

1. **Reports are cumulative from 1 January.** `months = 12` is the whole year. Months must not be added up.
2. **Amounts are in thousand AMD** in all community tables. Institutions and administrations use different units: look at `unit`.
3. **Figures are quoted as published.** Errors of the sources are not corrected but listed in `qc_issue`. See [data quality](docs/en/data_quality.md).

## Notebooks

The same notebook in three languages, with saved results: [English](docs/en/examples.ipynb), [Հայերեն](docs/hy/examples.ipynb), [Русский](docs/ru/examples.ipynb). It shows every dataset with queries and charts. `make lab LANG=en` opens it, **Run → Run All Cells** runs it. `make notebook` runs all three without a browser.

## Documentation

| Page | What is in it |
|---|---|
| [Sources](docs/en/sources.md) | sites, sections, what is and is not collected |
| [Files](docs/en/files.md) | forms of the documents and how they are read |
| [Database](docs/en/database.md) | tables, keys, views, example queries |
| [Data dictionary](docs/en/data_dictionary.md) | every table and column |
| [Data quality](docs/en/data_quality.md) | checks, known errors, limits |
| [What is collected](docs/en/inventory.md) | documents and years for every marz |
| [Maintenance](docs/en/maintenance.md) | updating, translating, adding a new form |

## How the database is built

```
catalog → fetch → extract → parse → resolve → build → translate → build → docs → notebook → snapshot
```

`make all` runs everything from the sites to the snapshot, `make update` starts from the files that are already downloaded. `make help` lists the commands.

```
src/arm_reg_budgets/   one module per step, parsers/ recognises the forms
sql/                   schema and views
scripts/               notebooks and JupyterLab settings
data/catalog/          every page, document and file with its address and SHA-256
data/reference/        marzes, communities, budget lines, descriptions of columns
data/translations/     translation memory: machine, dictionary and manual translations
docs/{en,hy,ru}/       documentation and notebooks
tests/                 tests of the parsers
```

In git: the code, the catalogue, the translations and `data/arm_reg_budgets.duckdb.zst`. Not in git because of the size: the source files `data/raw/` and the Parquet files `data/parquet/`.

## License

- Code (`src/`, `scripts/`, `sql/`, `tests/`, `Makefile` and the code cells of the notebooks) is licensed under the [MIT License](LICENSE).
- Data and documentation (the database and its snapshots, `data/catalog/`, `data/reference/`, `data/translations/` and `docs/`) are licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](LICENSE-DATA). Credit them as: Budgets of the marzes and communities of Armenia, Open Data Armenia, <https://github.com/opendataam/arm-reg-budgets>.
- The source documents were published by the marz administrations and are not covered by these licenses. When you quote a figure, also name the marz administration as the source.
