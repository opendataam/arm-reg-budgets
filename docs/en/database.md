# Database

**English** | [Հայերեն](../hy/database.md) | [Русский](../ru/database.md)

`data/arm_reg_budgets.duckdb` is an ordinary DuckDB file. `make decompress` restores it from the compressed copy. Every table and column is described in the [data dictionary](data_dictionary.md) and, in English, in the database itself (`SELECT * FROM duckdb_columns()`).

## Structure

```
dim_region ── dim_community ──┬── fact_community_execution   reports on community budgets
                              ├── fact_community_budget      approved budgets
                              └── fact_community_indicator   staff, wages, debts, kindergartens
           ── dim_institution ─── fact_institution_budget    schools, health centres, museums
           ───────────────────┬── fact_region_execution      total rows of the reports
                              └── fact_region_budget         the administration itself

dim_budget_line, dim_indicator, dim_item, dim_measure, dim_part, dim_statement, dim_document_kind   names
meta_document → meta_file → meta_sheet → meta_column                                                sources
raw_cell                                                                                            cells of unrecognised sheets
qc_summary, qc_issue                                                                                checks
```

Each row of a fact table is one figure from one cell. `sheet_id`, `row_no` and `col_no` lead to that cell, and `v_source` gives the title and the address of the document.

## Keys that need an explanation

**`months`.** The number of months from 1 January that the report covers: 3 is a quarter, 6 a half-year, 12 a year. Reports are cumulative.

**`line_code`.** The official code of the budget classification.

| Codes | Meaning |
|---|---|
| `1000`–`1399` | revenue; `1100` taxes and duties, `1200` grants, `1300` other |
| `2000`–`3100` | expenditure by function: education, culture, housing |
| `4000`–`6000` | expenditure by economic type: wages, services, construction |
| `8000`–`8999` | deficit and its financing |
| `M01`, `M06`, … | lines without an official code: own revenue, balances at the start of the year |

**`part`.** A community budget has an administrative part (`admin`, current spending) and a fund part (`fund`, capital spending). `total` is not their simple sum: money moved from one part to the other (line `1392`) is counted once.

**`measure`.** `plan_annual` is the plan for the year, `plan_period` the plan for the reported months, `actual` the result. Statements of institutions also have `cash` and others, see `dim_measure`.

**`community_id`.** Communities were merged between 2015 and 2022. The database keeps every community as it was named in its time. A merged community and its former parts are different rows; `dim_community` says which is which.

## Views

| View | Use it for |
|---|---|
| `v_community_summary` | one row per community and year: revenue, own revenue, expenditure, plan and actual |
| `v_community_annual` | all budget lines from the last report of each year |
| `v_community_execution` | all budget lines for every reported period |
| `v_region_execution` | the total row of the marz |
| `v_community_budget` | approved budgets |
| `v_community_indicator` | staff, wages, debts, kindergartens |
| `v_institution_budget` | schools and other institutions |
| `v_region_budget` | the administrations |
| `v_document`, `v_source`, `v_coverage` | documents, address of a figure, which periods exist |

All views have names in three languages: `..._hy`, `..._en`, `..._ru`.

## Examples

Structure of the revenue of a community:

```sql
SELECT line_code, line_en, part, plan_thousand_amd, actual_thousand_amd
FROM v_community_annual
WHERE community_en = 'Dilijan' AND fiscal_year = 2024 AND classification = 'revenue'
ORDER BY line_code, part;
```

Where a figure comes from:

```sql
SELECT s.url, s.sheet_name, f.row_no, f.col_no, f.value
FROM fact_community_execution f JOIN v_source s USING (sheet_id)
WHERE community_id = 'AM-TV.dilijan' AND fiscal_year = 2024 AND months = 12 AND line_code = '1000' AND part = 'total';
```

Without reports that contradict the others:

```sql
SELECT f.* FROM fact_community_execution f JOIN meta_sheet s USING (sheet_id) WHERE NOT s.suspicious;
```

## Other tools

`make snapshot` writes every table and view to `data/parquet/`. Pandas, R, Power BI and others read these files without DuckDB.
