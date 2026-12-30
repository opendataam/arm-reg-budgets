# Data dictionary

**English** | [Հայերեն](../hy/data_dictionary.md) | [Русский](../ru/data_dictionary.md)

This page is written by `make docs`. Do not edit it by hand.

## Tables

### `dim_region`

Marzes (regions) of Armenia, ISO 3166-2 codes. Yerevan is not a marz and is not covered

Rows: 10

| Column | Type | Meaning |
|---|---|---|
| `region_code` | VARCHAR | Marz, dim_region |
| `site` | VARCHAR | Subdomain of mtad.am with the official site of the marz |
| `url` | VARCHAR | Address on the site |
| `name_hy` | VARCHAR | Armenian name |
| `name_en` | VARCHAR | English name |
| `name_ru` | VARCHAR | Russian name |
| `center_en` | VARCHAR | Administrative centre |

### `dim_community`

Communities and settlements met in the reports, including the communities merged in 2015–2022

Rows: 923

| Column | Type | Meaning |
|---|---|---|
| `community_id` | VARCHAR | Community, dim_community. The key is stable: region code and Latin name |
| `region_code` | VARCHAR | Marz, dim_region |
| `name_hy` | VARCHAR | Armenian name |
| `name_en` | VARCHAR | English name |
| `name_ru` | VARCHAR | Russian name |
| `is_town` | BOOLEAN | true for urban communities |
| `territory_code` | VARCHAR | Code of a community that exists now (as in the arm-territories dataset), NULL for merged communities |
| `former_names` | VARCHAR | Earlier names, separated by semicolons |

### `dim_budget_line`

Lines of the official community budget forms: 1xxx revenue, 2xxx functional, 4xxx–6xxx economic, 8xxx financing. Codes M.. and codes with + are added by the project for lines the marzes report outside the forms

Rows: 551

| Column | Type | Meaning |
|---|---|---|
| `line_code` | VARCHAR | Line of the budget form, dim_budget_line |
| `classification` | VARCHAR | revenue, functional, economic, financing or memo |
| `parent_code` | VARCHAR | Line above in the hierarchy |
| `level` | INTEGER | Depth in the hierarchy, 0 = total |
| `article_code` | VARCHAR | Code of the article of the budget classification, if the form has one |
| `name_hy` | VARCHAR | Armenian name |
| `name_en` | VARCHAR | English name |
| `name_ru` | VARCHAR | Russian name |

### `dim_measure`

What the amount shows: plan, actual, balance

Rows: 16

| Column | Type | Meaning |
|---|---|---|
| `measure` | VARCHAR | What the amount shows, dim_measure |
| `sort_order` | INTEGER | Order for output |
| `name_hy` | VARCHAR | Armenian name |
| `name_en` | VARCHAR | English name |
| `name_ru` | VARCHAR | Russian name |

### `dim_part`

Parts of a community budget: administrative and fund

Rows: 3

| Column | Type | Meaning |
|---|---|---|
| `part` | VARCHAR | Part of the budget: total, admin, fund (dim_part) |
| `name_hy` | VARCHAR | Armenian name |
| `name_en` | VARCHAR | English name |
| `name_ru` | VARCHAR | Russian name |

### `dim_statement`

Kinds of financial statements of institutions

Rows: 9

| Column | Type | Meaning |
|---|---|---|
| `statement` | VARCHAR | Kind of the statement, dim_statement |
| `name_hy` | VARCHAR | Armenian name |
| `name_en` | VARCHAR | English name |
| `name_ru` | VARCHAR | Russian name |

### `dim_document_kind`

Kinds of documents by the section of the site

Rows: 12

| Column | Type | Meaning |
|---|---|---|
| `kind` | VARCHAR | Kind of the document, dim_document_kind |
| `name_hy` | VARCHAR | Armenian name |
| `name_en` | VARCHAR | English name |
| `name_ru` | VARCHAR | Russian name |

### `dim_indicator`

Columns of community tables that are not budget lines: staff, wages, debts, arrears, kindergartens. Dates and numbering are removed from the names

Rows: 454

| Column | Type | Meaning |
|---|---|---|
| `indicator_id` | INTEGER | Indicator, dim_indicator. Numbers can change when the database is rebuilt |
| `name_hy` | VARCHAR | Armenian name |
| `name_en` | VARCHAR | English name |
| `name_ru` | VARCHAR | Russian name |
| `unit` | VARCHAR | thousand_amd or count, decided by the words of the name |
| `translation_method` | VARCHAR | manual (written for this database by the AI agent that built it), dictionary (from the related databases), place (names of communities), lmstudio_…_checked (machine translation by a local model, read and accepted by the agent), lmstudio_… without _checked (nobody has read it, it may be wrong) or NULL when there is no translation |

### `dim_item`

Lines of the estimates and reports of institutions and of the Governor's Office. Spelling variants are joined

Rows: 6 493

| Column | Type | Meaning |
|---|---|---|
| `item_id` | INTEGER | Line of the report, dim_item. Numbers can change when the database is rebuilt |
| `name_hy` | VARCHAR | Armenian name |
| `name_en` | VARCHAR | English name |
| `name_ru` | VARCHAR | Russian name |
| `translation_method` | VARCHAR | manual (written for this database by the AI agent that built it), dictionary (from the related databases), place (names of communities), lmstudio_…_checked (machine translation by a local model, read and accepted by the agent), lmstudio_… without _checked (nobody has read it, it may be wrong) or NULL when there is no translation |

### `dim_institution`

Institutions subordinate to the marzes: schools, health centres, museums. English and Russian names are built by rules

Rows: 2 012

| Column | Type | Meaning |
|---|---|---|
| `institution_id` | VARCHAR | Institution, dim_institution |
| `region_code` | VARCHAR | Marz, dim_region |
| `name_hy` | VARCHAR | Armenian name |
| `name_en` | VARCHAR | English name |
| `name_ru` | VARCHAR | Russian name |
| `institution_type` | VARCHAR | Type: Secondary School, Primary Health Care Centre and so on |
| `institution_key` | VARCHAR | Key that joins spellings: place and name, type, number |

### `meta_document`

Every document found in the budget sections of the sites. in_scope = false: council decisions and reports that are not about budgets, they are catalogued but not downloaded

Rows: 32 812

| Column | Type | Meaning |
|---|---|---|
| `document_id` | VARCHAR | Document, meta_document (site and hash of the address) |
| `region_code` | VARCHAR | Marz, dim_region |
| `kind` | VARCHAR | Kind of the document, dim_document_kind |
| `in_scope` | BOOLEAN | The document is about money and was requested from the site |
| `title_hy` | VARCHAR | Title in the source |
| `label_en` | VARCHAR | Description built from the kind, marz, community and period, not a translation of the title |
| `label_ru` | VARCHAR | The same in Russian |
| `page_title_hy` | VARCHAR | Title of the page |
| `url` | VARCHAR | Address on the site |
| `page_url` | VARCHAR | Address of the page |
| `extension` | VARCHAR | Extension in the address |
| `format` | VARCHAR | Format by content: xls, xlsx, doc, docx, pdf, zip… |
| `http_status` | INTEGER | 200 downloaded, 404 dead link on the site, NULL not requested |
| `bytes` | BIGINT | Size in bytes |
| `sha256` | VARCHAR | SHA-256 of the file |
| `server_date` | DATE | Date of the file on the server, only where the title has no year |

### `meta_document_link`

Pages where the document is published, one document can be linked from several pages

Rows: 34 886

| Column | Type | Meaning |
|---|---|---|
| `document_id` | VARCHAR | Document, meta_document (site and hash of the address) |
| `kind` | VARCHAR | Kind of the document, dim_document_kind |
| `page_url` | VARCHAR | Address of the page |
| `page_title_hy` | VARCHAR | Title of the page |
| `title_hy` | VARCHAR | Title in the source |
| `position` | INTEGER | Order of the link on the page |

### `meta_file`

Files: documents and members of archives (file_id = document_id/number)

Rows: 23 045

| Column | Type | Meaning |
|---|---|---|
| `file_id` | VARCHAR | File, meta_file |
| `document_id` | VARCHAR | Document, meta_document (site and hash of the address) |
| `member_name` | VARCHAR | Path inside the archive |
| `format` | VARCHAR | Format by content: xls, xlsx, doc, docx, pdf, zip… |
| `bytes` | BIGINT | Size in bytes |
| `sha256` | VARCHAR | SHA-256 of the file |
| `status` | VARCHAR | Result of reading |
| `sheet_count` | INTEGER | Number of sheets or tables |
| `page_count` | INTEGER | Number of pages, PDF |
| `text_layer` | VARCHAR | For PDF: armenian, garbled (font without Unicode) or none (a scan) |
| `error` | VARCHAR | Why the file could not be read |

### `meta_sheet`

Sheets of workbooks and tables of Word and PDF files, with everything the project decided about them

Rows: 48 921

| Column | Type | Meaning |
|---|---|---|
| `sheet_id` | VARCHAR | Source sheet, meta_sheet (file_id#sheet number) |
| `file_id` | VARCHAR | File, meta_file |
| `document_id` | VARCHAR | Document, meta_document (site and hash of the address) |
| `sheet_no` | INTEGER | Number of the sheet in the file, from 1 |
| `sheet_name` | VARCHAR | Name of the sheet |
| `title_hy` | VARCHAR | Title in the source |
| `form` | VARCHAR | Recognised form: community_matrix, community_indicator, community_budget, item_table, institution_matrix, other, text, empty, hidden, personal_data |
| `classification` | VARCHAR | revenue, functional, economic, financing or memo |
| `unit` | VARCHAR | Unit: thousand_amd, million_amd, amd, usd, count, percent, year or unknown |
| `region_code` | VARCHAR | Marz, dim_region |
| `fiscal_year` | INTEGER | Budget year |
| `months` | INTEGER | Months covered by the report: 3 = first quarter, 12 = whole year |
| `as_of_date` | DATE | Last day of the reporting period |
| `period_rule` | VARCHAR | How the period was found. agreed: title and heading are equal, heading or title: only one is known, title_differs: the heading was not updated, heading_differs: the heading wins, stale_sheet: an old sheet left in the workbook, other_marz: a sheet of another marz, page_or_cover: from the page or the cover sheet, server_date: the year is taken from the date of the file |
| `source_rank` | INTEGER | When several sheets report the same figure the highest rank wins: 3 agreed, 2 single source, 1 resolved conflict, 0 stale sheet, −1 sheet of another marz |
| `community_id` | VARCHAR | Community, dim_community. The key is stable: region code and Latin name |
| `institution_id` | VARCHAR | Institution, dim_institution |
| `statement` | VARCHAR | Kind of the statement, dim_statement |
| `version` | VARCHAR | initial, amended (the title says changed or adjusted) or execution (the form has actual figures) |
| `target` | VARCHAR | Fact table with the values of the sheet, raw_cell, or NULL when the values are not loaded |
| `status` | VARCHAR | loaded, or the reason why not: duplicate, stale_copy, foreign_template, personal_data, unstructured, double_breakdown, no_period, no_communities, text, empty, hidden |
| `value_count` | INTEGER | Number of recognised amounts |
| `suspicious` | BOOLEAN | The report contradicts the other reports of the year: the total of the marz falls although reports are cumulative. The figures are loaded, v_community_annual leaves them out |

### `meta_column`

Original captions of the columns of community tables and how they were understood

Rows: 214 427

| Column | Type | Meaning |
|---|---|---|
| `sheet_id` | VARCHAR | Source sheet, meta_sheet (file_id#sheet number) |
| `col_no` | INTEGER | Column of the sheet, from 1 |
| `label_hy` | VARCHAR | Caption of the column in the source |
| `line_code` | VARCHAR | Line of the budget form, dim_budget_line |
| `part` | VARCHAR | Part of the budget: total, admin, fund (dim_part) |
| `measure` | VARCHAR | What the amount shows, dim_measure |
| `column_year` | INTEGER | Year named in the caption of the column |

### `meta_build`

Date of the collection, versions and counters of the build

Rows: 2

| Column | Type | Meaning |
|---|---|---|
| `key` | VARCHAR | Name of the property |
| `value` | VARCHAR | Published amount |

### `fact_community_execution`

Execution of community budgets by budget line, cumulative from 1 January. Thousand AMD. Zero values are not stored

Rows: 2 483 222

| Column | Type | Meaning |
|---|---|---|
| `region_code` | VARCHAR | Marz, dim_region |
| `community_id` | VARCHAR | Community, dim_community. The key is stable: region code and Latin name |
| `fiscal_year` | INTEGER | Budget year |
| `months` | INTEGER | Months covered by the report: 3 = first quarter, 12 = whole year |
| `as_of_date` | DATE | Last day of the reporting period |
| `line_code` | VARCHAR | Line of the budget form, dim_budget_line |
| `part` | VARCHAR | Part of the budget: total, admin, fund (dim_part) |
| `measure` | VARCHAR | What the amount shows, dim_measure |
| `value` | DOUBLE | Published amount |
| `sheet_id` | VARCHAR | Source sheet, meta_sheet (file_id#sheet number) |
| `row_no` | INTEGER | Row of the sheet, from 1 |
| `col_no` | INTEGER | Column of the sheet, from 1 |

### `fact_region_execution`

Total rows of the same tables as printed in the source. Do not add them to the rows of communities. Thousand AMD

Rows: 117 752

| Column | Type | Meaning |
|---|---|---|
| `region_code` | VARCHAR | Marz, dim_region |
| `fiscal_year` | INTEGER | Budget year |
| `months` | INTEGER | Months covered by the report: 3 = first quarter, 12 = whole year |
| `as_of_date` | DATE | Last day of the reporting period |
| `line_code` | VARCHAR | Line of the budget form, dim_budget_line |
| `part` | VARCHAR | Part of the budget: total, admin, fund (dim_part) |
| `measure` | VARCHAR | What the amount shows, dim_measure |
| `value` | DOUBLE | Published amount |
| `sheet_id` | VARCHAR | Source sheet, meta_sheet (file_id#sheet number) |
| `row_no` | INTEGER | Row of the sheet, from 1 |
| `col_no` | INTEGER | Column of the sheet, from 1 |

### `fact_community_indicator`

Staff, wage funds, debts, arrears, kindergartens and other columns without a budget line. The unit is in dim_indicator

Rows: 217 994

| Column | Type | Meaning |
|---|---|---|
| `region_code` | VARCHAR | Marz, dim_region |
| `community_id` | VARCHAR | Community, dim_community. The key is stable: region code and Latin name |
| `fiscal_year` | INTEGER | Budget year |
| `months` | INTEGER | Months covered by the report: 3 = first quarter, 12 = whole year |
| `as_of_date` | DATE | Last day of the reporting period |
| `indicator_id` | INTEGER | Indicator, dim_indicator. Numbers can change when the database is rebuilt |
| `reference_year` | INTEGER | Year named in the caption of the column, for example the year of a debt |
| `part` | VARCHAR | Part of the budget: total, admin, fund (dim_part) |
| `measure` | VARCHAR | What the amount shows, dim_measure |
| `value` | DOUBLE | Published amount |
| `sheet_id` | VARCHAR | Source sheet, meta_sheet (file_id#sheet number) |
| `row_no` | INTEGER | Row of the sheet, from 1 |
| `col_no` | INTEGER | Column of the sheet, from 1 |

### `fact_community_budget`

Approved budgets of single communities (six sections of the official form). Thousand AMD

Rows: 412 806

| Column | Type | Meaning |
|---|---|---|
| `region_code` | VARCHAR | Marz, dim_region |
| `community_id` | VARCHAR | Community, dim_community. The key is stable: region code and Latin name |
| `fiscal_year` | INTEGER | Budget year |
| `months` | INTEGER | Months covered by the report: 3 = first quarter, 12 = whole year |
| `version` | VARCHAR | initial, amended (the title says changed or adjusted) or execution (the form has actual figures) |
| `line_code` | VARCHAR | Line of the budget form, dim_budget_line |
| `article_code` | VARCHAR | Economic article in section 6, where functional lines are split by articles, NULL in the other sections |
| `part` | VARCHAR | Part of the budget: total, admin, fund (dim_part) |
| `measure` | VARCHAR | What the amount shows, dim_measure |
| `value` | DOUBLE | Published amount |
| `sheet_id` | VARCHAR | Source sheet, meta_sheet (file_id#sheet number) |
| `row_no` | INTEGER | Row of the sheet, from 1 |
| `col_no` | INTEGER | Column of the sheet, from 1 |

### `fact_institution_budget`

Estimates and financial reports of schools, health centres and other institutions of the marzes. Order of the lines: sheet_id, row_no

Rows: 1 241 081

| Column | Type | Meaning |
|---|---|---|
| `region_code` | VARCHAR | Marz, dim_region |
| `institution_id` | VARCHAR | NULL when the sheet names no institution or is a summary of all institutions of the marz |
| `fiscal_year` | INTEGER | Budget year |
| `months` | INTEGER | Months covered by the report: 3 = first quarter, 12 = whole year |
| `statement` | VARCHAR | Kind of the statement, dim_statement |
| `item_id` | INTEGER | Line of the report, dim_item. Numbers can change when the database is rebuilt |
| `article_code` | VARCHAR | Code of the economic article printed in the row |
| `item_no` | VARCHAR | Number of the row as printed |
| `measure` | VARCHAR | What the amount shows, dim_measure |
| `value` | DOUBLE | Published amount |
| `unit` | VARCHAR | Unit written on the sheet: thousand_amd, million_amd, amd or unknown (then usually thousand AMD) |
| `sheet_id` | VARCHAR | Source sheet, meta_sheet (file_id#sheet number) |
| `row_no` | INTEGER | Row of the sheet, from 1 |
| `col_no` | INTEGER | Column of the sheet, from 1 |

### `fact_region_budget`

State budget money of the Governor's Office: requests, distribution by programmes, reports on financing. Units differ by column

Rows: 44 604

| Column | Type | Meaning |
|---|---|---|
| `region_code` | VARCHAR | Marz, dim_region |
| `kind` | VARCHAR | Kind of the document, dim_document_kind |
| `fiscal_year` | INTEGER | Budget year |
| `months` | INTEGER | Months covered by the report: 3 = first quarter, 12 = whole year |
| `item_id` | INTEGER | Line of the report, dim_item. Numbers can change when the database is rebuilt |
| `article_code` | VARCHAR | Code of the economic article printed in the row |
| `program_code` | VARCHAR | Code of the state budget programme printed in the row |
| `item_no` | VARCHAR | Number of the row as printed |
| `measure` | VARCHAR | What the amount shows, dim_measure |
| `column_year` | INTEGER | Year named in the caption of the column |
| `column_label_hy` | VARCHAR | Caption of the column in the source |
| `value` | DOUBLE | Published amount |
| `unit` | VARCHAR | Unit: thousand_amd, million_amd, amd, usd, count, percent, year or unknown |
| `sheet_id` | VARCHAR | Source sheet, meta_sheet (file_id#sheet number) |
| `row_no` | INTEGER | Row of the sheet, from 1 |
| `col_no` | INTEGER | Column of the sheet, from 1 |

### `raw_cell`

Cells of sheets whose form is not recognised: staff lists, calculations of the medium-term programme, appendices. Not translated

Rows: 2 769 611

| Column | Type | Meaning |
|---|---|---|
| `sheet_id` | VARCHAR | Source sheet, meta_sheet (file_id#sheet number) |
| `row_no` | INTEGER | Row of the sheet, from 1 |
| `col_no` | INTEGER | Column of the sheet, from 1 |
| `text_hy` | VARCHAR | Text of the cell |
| `number` | DOUBLE | Number in the cell |

### `qc_issue`

Findings of the automatic checks. The figures are not corrected, the sources are quoted as they are

Rows: 5 361

| Column | Type | Meaning |
|---|---|---|
| `check_name` | VARCHAR | Name of the check, qc_summary |
| `severity` | VARCHAR | info, warning or error |
| `region_code` | VARCHAR | Marz, dim_region |
| `sheet_id` | VARCHAR | Source sheet, meta_sheet (file_id#sheet number) |
| `subject` | VARCHAR | What the finding is about: community, year, months, line |
| `expected` | DOUBLE | Value the check expected |
| `found` | DOUBLE | Value in the source |

### `qc_summary`

Totals of the automatic checks

Rows: 15

| Column | Type | Meaning |
|---|---|---|
| `check_name` | VARCHAR | Name of the check, qc_summary |
| `checked` | BIGINT | Number of checked cases |
| `passed` | BIGINT | Number of passed cases |
| `description_hy` | VARCHAR | What is checked, Armenian |
| `description_en` | VARCHAR | What is checked, English |
| `description_ru` | VARCHAR | What is checked, Russian |

## Views

### `v_community_execution`

fact_community_execution with names in three languages

Columns: `region_code`, `region_hy`, `region_en`, `region_ru`, `community_id`, `community_hy`, `community_en`, `community_ru`, `is_town`, `fiscal_year`, `months`, `as_of_date`, `classification`, `line_code`, `parent_code`, `level`, `line_hy`, `line_en`, `line_ru`, `part`, `part_hy`, `part_en`, `part_ru`, `measure`, `measure_hy`, `measure_en`, `measure_ru`, `value_thousand_amd`, `sheet_id`, `row_no`, `col_no`.

### `v_region_execution`

Totals of the marzes as printed in the reports, with names

Columns: `region_code`, `region_hy`, `region_en`, `region_ru`, `fiscal_year`, `months`, `as_of_date`, `classification`, `line_code`, `parent_code`, `level`, `line_hy`, `line_en`, `line_ru`, `part`, `measure`, `measure_hy`, `measure_en`, `measure_ru`, `value_thousand_amd`, `sheet_id`, `row_no`, `col_no`.

### `v_community_annual`

The latest report of every marz and year: annual plan and actual side by side. months = 12 means that the year is complete. Reports that contradict the others (meta_sheet.suspicious) are left out

Columns: `region_code`, `region_hy`, `region_en`, `region_ru`, `community_id`, `community_hy`, `community_en`, `community_ru`, `is_town`, `fiscal_year`, `months`, `as_of_date`, `classification`, `line_code`, `line_hy`, `line_en`, `line_ru`, `part`, `plan_thousand_amd`, `actual_thousand_amd`.

### `v_community_summary`

One row per community and year from the latest report, thousand AMD: revenue, own revenue, expenditure and its two parts

Columns: `region_code`, `region_hy`, `region_en`, `region_ru`, `community_id`, `community_hy`, `community_en`, `community_ru`, `is_town`, `fiscal_year`, `revenue_months`, `expenditure_months`, `revenue_plan`, `revenue_actual`, `own_revenue_actual`, `expenditure_plan`, `expenditure_actual`, `administrative_expenditure_actual`, `fund_expenditure_actual`.

### `v_community_indicator`

fact_community_indicator with names in three languages

Columns: `region_code`, `region_hy`, `region_en`, `region_ru`, `community_id`, `community_hy`, `community_en`, `community_ru`, `fiscal_year`, `months`, `as_of_date`, `indicator_id`, `indicator_hy`, `indicator_en`, `indicator_ru`, `unit`, `reference_year`, `part`, `measure`, `value`, `sheet_id`, `row_no`, `col_no`.

### `v_community_budget`

fact_community_budget with names in three languages

Columns: `region_code`, `region_hy`, `region_en`, `region_ru`, `community_id`, `community_hy`, `community_en`, `community_ru`, `fiscal_year`, `months`, `version`, `classification`, `line_code`, `parent_code`, `level`, `line_hy`, `line_en`, `line_ru`, `article_code`, `part`, `measure`, `value_thousand_amd`, `sheet_id`, `row_no`, `col_no`.

### `v_institution_budget`

fact_institution_budget with names in three languages and the value converted to thousand AMD

Columns: `region_code`, `region_hy`, `region_en`, `region_ru`, `institution_id`, `institution_hy`, `institution_en`, `institution_ru`, `institution_type`, `fiscal_year`, `months`, `statement`, `statement_hy`, `statement_en`, `statement_ru`, `item_id`, `item_hy`, `item_en`, `item_ru`, `article_code`, `item_no`, `measure`, `measure_hy`, `measure_en`, `measure_ru`, `value`, `unit`, `value_thousand_amd`, `suspicious`, `sheet_id`, `row_no`, `col_no`.

### `v_region_budget`

fact_region_budget with names in three languages

Columns: `region_code`, `region_hy`, `region_en`, `region_ru`, `kind`, `kind_hy`, `kind_en`, `kind_ru`, `fiscal_year`, `months`, `item_id`, `item_hy`, `item_en`, `item_ru`, `article_code`, `program_code`, `item_no`, `measure`, `column_year`, `column_label_hy`, `value`, `unit`, `sheet_id`, `row_no`, `col_no`.

### `v_document`

Catalogue of documents with the number of sheets that are loaded

Columns: `document_id`, `region_code`, `region_hy`, `region_en`, `region_ru`, `kind`, `kind_hy`, `kind_en`, `kind_ru`, `in_scope`, `title_hy`, `label_en`, `label_ru`, `url`, `http_status`, `format`, `bytes`, `sheets`, `loaded_sheets`.

### `v_source`

From a sheet_id of any fact table to the document on the site

Columns: `sheet_id`, `sheet_name`, `sheet_title_hy`, `member_name`, `document_id`, `document_title_hy`, `label_en`, `label_ru`, `url`.

### `v_coverage`

What years and periods are available for every marz and dataset

Columns: `region_code`, `region_hy`, `region_en`, `region_ru`, `dataset`, `fiscal_year`, `periods`, `facts`.
