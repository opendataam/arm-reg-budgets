# Files and how they are read

**English** | [Հայերեն](../hy/files.md) | [Русский](../ru/files.md)

Most documents are Excel workbooks (`xls`, `xlsx`), some are PDF and Word files, many are packed in ZIP or RAR archives. The format is decided by the content, not by the extension: some `.xls` files are really XML tables of accounting programs. Files are kept unchanged in `data/raw/files/`.

## Forms

The program does not rely on file names. It recognises the form of each sheet (`meta_sheet.form`).

| Form | What it looks like | Goes to |
|---|---|---|
| `community_matrix` | rows are communities, columns are budget lines with codes («տող 1111») | `fact_community_execution`, total rows to `fact_region_execution` |
| `community_indicator` | rows are communities, columns are staff, wages, debts, arrears | `fact_community_indicator` |
| `community_budget` | the official form of one community: line codes in rows, six sections | `fact_community_budget` |
| `item_table` | an estimate or a report: names of expenses in rows | `fact_institution_budget` or `fact_region_budget` |
| `institution_matrix` | rows are schools, columns are income and expenditure | `fact_institution_budget` |
| `other` | everything else | `raw_cell` |

## How a sheet is understood

1. **Cells.** `extract` reads the cells and the merged ranges. Word tables and PDF files with a text layer are read as tables too. Old fonts (ArmSCII) are converted to Unicode.
2. **Header.** The header of 3–8 rows is unfolded, so every column gets its full path, for example "Total revenue > annual plan".
3. **Budget line.** The line is found by its code. If there is no code, by the formula in brackets or by the official name.
4. **Period.** It is looked for in the title of the document and in the heading of the sheet. "As of 1 April" means three months. Headings are often left from the previous report. If the two disagree, a set of rules decides and `period_rule` says which one was used.
5. **Community.** Spelling variants, former names and typing errors are listed in `data/reference/communities.csv` and `community_aliases.csv`. Towns and villages with the same name (Masis, Ararat, Armavir) are told apart.
6. **Repeats.** Workbooks often contain old sheets and sheets of other marzes, left there as a template. If the same figure is found several times, the sheet with the higher `source_rank` wins.

## Units

The forms of communities are in thousand AMD. Some communities fill them in in AMD: such files are found by size and divided by 1000 (`meta_sheet.unit = 'amd'`). For institutions and administrations the published value and its unit are stored; `v_institution_budget` also has the value in thousand AMD.

## What is not loaded

- Percentages and differences: they can be calculated.
- Zeros: a missing row in a fact table means zero or an empty cell.
- Lists of people: debtors, staff lists and sole traders with names, tables with numbers of identity documents, statements of treasury accounts. They are only in the catalogue, with status `personal_data`.
- Names of private persons in other tables and in titles of decisions: a full name (surname and given name) is replaced by «ֆիզիկական անձ» (natural person), the figure stays. The name is recognised by its form and by the list `data/reference/given_names.csv`, so a rare name can be missed. Officials who sign with an initial, governors in titles of their reports and institutions named after people are left as they are.
- Hidden sheets.
