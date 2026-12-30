# Data quality

**English** | [Հայերեն](../hy/data_quality.md) | [Русский](../ru/data_quality.md)

The database quotes the sources. Wrong figures are not corrected: they are found by checks and listed in `qc_issue`, each with its sheet. `qc_summary` has the totals. `make qc` prints them.

<!-- begin:checks -->

| Check | Meaning | Checked | Passed |
|---|---|---:|---|
| `parts_sum` | Revenue: total = administrative + fund - line 1392 (transfer from the administrative to the fund budget) | 41 906 | 99.5 % |
| `region_total` | Sum of the communities = the total row of the table | 117 720 | 97.9 % |
| `revenue_children` | Community budget, administrative part: total revenue (1000) = 1100 + 1200 + 1300 | 1 428 | 94.7 % |
| `expenditure_parts` | Expenditure (4000): total = administrative + fund − line 1392 | 22 662 | 99.8 % |
| `report_sequence` | The report does not contradict the other reports of the year (the total of the marz does not fall) | 2 517 | 99.8 % |
| `cumulative_growth` | Actual revenue does not fall during the year (reports are cumulative) | 29 871 | 99.1 % |
| `scale_jump` | The annual plan changes less than 20 times against the previous year (unit error or merger of communities) | 3 821 | 99.9 % |
| `budget_balance` | Community budget: functional and economic expenditure are equal | 1 516 | 91.7 % |
| `budget_vs_report` | The approved community budget is close to the annual plan in the report of the marz | 1 514 | 97.5 % |
| `unmatched_name` | The name of the community is found in the reference list | 941 | 98.0 % |
| `dead_link` | The link on the site works | 9 952 | 91.4 % |
| `unread_file` | The file was read | 23 045 | 99.8 % |
| `scanned_pdf` | The PDF has a readable text layer (scans are not recognised) | 1 934 | 37.4 % |
| `translated_value` | The name of the line is translated into English and Russian (distinct names are counted) | 9 085 | 99.9 % |
| `translated_figure` | The figure has a translated name of the line (figures are counted) | 1 503 679 | 100.0 % |

<!-- end:checks -->

```sql
-- which reports of a marz have problems
SELECT check_name, subject, expected, found, url
FROM qc_issue LEFT JOIN v_source USING (sheet_id)
WHERE region_code = 'AM-LO' AND severity = 'warning';
```

## Errors of the sources

- **Sums that do not add up.** Tables are filled in by hand. Sometimes the total row was not updated or a formula misses a community.
- **Wrong files.** A link with the title of one community or period can lead to the file of another.
- **Old headings.** The date in the heading is often left from the previous report. The rule that chose the period is in `meta_sheet.period_rule`; `title_differs` and `heading_differs` mark the disputed cases.
- **Contradicting reports.** A cumulative total cannot fall during the year. A report that breaks the row of the others has `meta_sheet.suspicious = true`. `v_community_annual` and `v_community_summary` leave such reports out; `v_institution_budget` shows the mark in the column `suspicious`.
- **Negative expenditure** is not an error. Income from the sale of land is deducted from capital expenditure (lines `8100`–`8400`), and in some years it is larger than the spending.

## Limits of the processing

- **Scans are not read.** The check `scanned_pdf` shows how many PDF files have no text layer. They are in `meta_file` with their addresses.
- **Unrecognised forms** are kept as cells in `raw_cell`, with `status = 'unstructured'` in `meta_sheet`.
- **Several versions of one estimate.** Institutions publish an estimate and its amended versions. All of them are loaded; `sheet_id` tells them apart. Do not add up the figures of an institution without choosing one sheet.
- **Names of institutions** are written in many ways. Most variants are joined, but some schools can still appear twice.
- **Zeros are not stored.** A missing row means zero or an empty cell.

## Translations

Names of marzes, communities and institutions come from reference tables. Budget lines follow the official classification. Names of articles and indicators have three origins, shown in `translation_method`: `dictionary` (translations of related databases), `manual` (written for this database by the AI agent that built it) and `lmstudio_…` (a local translation model). No professional translator has proofread them, so check the Armenian name when the wording matters.

The agent has read all machine translations that are in use, about 2,000 names. About 560 of them are kept and marked `lmstudio_…_checked`. The others were wrong, clumsy or used different terms and were replaced. **A name marked `lmstudio_…` without `_checked` has not been read by anyone, and about a third of such names may be wrong.** They can appear when new documents are added. To leave them out, use `translation_method NOT LIKE 'lmstudio%' OR translation_method LIKE '%_checked'`.

Schools shorten the names of the lines in their own way and make typing errors. The meaning was restored from the neighbouring rows, so some readings of rare abbreviations are a guess. Eight names could not be understood: `name_en` and `name_ru` are NULL there. The check `translated_value` counts distinct names, `translated_figure` counts figures. `make translate build` translates the names of new documents.

## Compare with care

- **Years before and after a merger.** The number of communities fell from about 900 to 70. Compare totals of a marz, not single communities.
- **Incomplete years.** The current year has fewer months. Use `revenue_months = 12` and `expenditure_months = 12`.
- **Marzes without data.** A marz that did not publish a report is missing from the total for the country. See [What is collected](inventory.md). Two large gaps come from the sites: the links to Kotayk's reports on communities for 2011–2015 and to most files of Ararat for 2012–2015 are dead, and Kotayk has no such reports for 2016. Ararat has no reports on communities after 2021, Kotayk after the first half of 2023.
- **Yerevan is not included**, so the sum is not the total for all communities of Armenia.
