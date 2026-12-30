# Sources

**English** | [Հայերեն](../hy/sources.md) | [Русский](../ru/sources.md)

## Sites

Every marz has an official site on `mtad.am`: `aragatsotn`, `ararat`, `armavir`, `gegharkunik`, `kotayk`, `lori`, `shirak`, `syunik`, `vdzor` (Vayots Dzor) and `tavush`. The sites answer only over HTTP, share one engine and are in Armenian. The budget sections are listed in `data/reference/sections.csv`.

| Section | Contents |
|---|---|
| Revenues, expenditure of community budgets | monthly tables "communities × budget lines", mostly since 2015 |
| Community budgets | approved budgets, one file per community, often in ZIP archives |
| Staff, wages, community organisations | wage funds, number of staff, kindergartens, debts |
| Budgets of educational and health institutions | estimates, cash flow statements, annual reports |
| Budget and reports of the administration | estimates, budget requests, reports on financing |
| Medium-term expenditure programmes, subventions | budget requests and lists of projects |
| Decisions of community councils | texts of decisions of all kinds |

## What was taken

The crawler walks every budget section and keeps each link to a document in `meta_document`, with the page where it was found. Documents about money are downloaded (`in_scope = true`). From the decisions of councils only those with words such as budget, tax, duty or fee in the title are taken: the others are about land, names of streets and so on. They stay in the catalogue with their address.

The number of documents by marz and kind is in [What is collected](inventory.md).

## What is missing

- **Dead links.** Some links on the sites return 404. They are in the catalogue with `http_status = 404`. The files are not on the sites any more.
- **Gaps in publication.** Some marzes stopped publishing or skip months. The tables in [What is collected](inventory.md) show the gaps.
- **Scans.** PDF files without a text layer are downloaded and catalogued, but their figures are not read.
- **Yerevan.** The capital has its own budget and its own site, and is not a marz.
- **Sites of the communities.** Large communities publish their budgets on their own sites. These are not covered.

## Terms

The files are published by state bodies for the public. The database keeps the address of the source for every figure. When you quote a figure, name the marz administration as the source.
