# Սպասարկում

[English](../en/maintenance.md) | **Հայերեն** | [Русский](../ru/maintenance.md)

## Տվյալների թարմացում

```bash
make catalog fetch    # միայն նոր հղումներ և նոր ֆայլեր
make update           # մնացած ամեն ինչ՝ մինչև սեղմված պատճեն
make qc               # նայել ստուգումները
```

Նոր ամիսը պահանջում է մի քանի րոպե։ Առաջին ամբողջական ներբեռնումը տևում է մեկ-երկու ժամ, որովհետև կայքերը դանդաղ են, և զբաղեցնում 7 ԳԲ։ `fetch`-ը շարունակում է կանգնած տեղից. `data/raw/files/` պանակում արդեն եղած ֆայլերը կրկին չեն ներբեռնվում։ Եթե որոշ ներբեռնումներ ընդհատվել են, գործարկեք այն նորից։

Commit են արվում `data/catalog/`, `data/translations/`, `docs/` և `data/arm_reg_budgets.duckdb.zst`։

## Քայլեր

| Քայլ | Կարդում է | Գրում է |
|---|---|---|
| `catalog` | կայքերը | `data/catalog/documents.json.gz` |
| `fetch` | ցանկը | `data/raw/files/`, `data/catalog/files.json`, `members.json` |
| `extract` | ֆայլերը | `data/interim/cells/`, `data/catalog/extraction.json` |
| `parse` | բջիջները | `data/interim/parsed/`՝ յուրաքանչյուր թերթի ձևը և թվերը |
| `resolve` | վերլուծված թերթերը | `data/interim/resolved/`՝ մարզ, ժամանակաշրջան, համայնք, հաստատություն |
| `build` | վերը նշվածը, `data/reference/`, `data/translations/`, `sql/` | `data/arm_reg_budgets.duckdb` |
| `translate` | `data/interim/untranslated.csv` | `data/translations/labels.csv` |
| `docs` | բազան | ստեղծվող էջերն ու հատվածները `docs/`-ում և README ֆայլերում |
| `snapshot` | բազան | `data/arm_reg_budgets.duckdb.zst`, `data/parquet/`, `data/release/` |

Վերլուծիչը փոխելուց հետո սկսեք `parse`-ից, `data/reference/`-ը կամ `sql/`-ը փոխելուց հետո՝ `build`-ից։ Յուրաքանչյուրը տևում է մոտ մեկ րոպե։

## Հաճախ հանդիպող գործեր

**Համայնքը չի ճանաչվել։** Այդպիսի անվանումները թվարկում է `unmatched_name` ստուգումը։ Ավելացրեք գրության տարբերակը `data/reference/community_aliases.csv` ֆայլում և գործարկեք `make resolve build`։

**Նոր համայնք։** Ավելացրեք երեք լեզվով անվանումներով տող `data/reference/communities.csv` ֆայլում։

**Աղյուսակի նոր ձև։** Գտեք թերթերը՝ `SELECT * FROM meta_sheet WHERE status = 'unstructured'`։ Դրանց բջիջները `raw_cell`-ում են։ Վերլուծիչները `src/arm_reg_budgets/parsers/` պանակում են՝ `matrix.py` (համայնքները տողերում), `lineform.py` (մեկ համայնքի բյուջե), `items.py` (նախահաշիվներ և հաշվետվություններ)։ `tests/`-ում ավելացրեք փոքր աղյուսակով թեստ։

**Սխալ թարգմանություն։** Ավելացրեք ճիշտը `data/translations/overrides.csv` ֆայլում՝ `reviewed = true`-ով։ Այն գերակա է բառարանի և մեքենայական թարգմանության նկատմամբ։ Եթե `labels.csv`-ի մեքենայական թարգմանությունը կարդացել եք և այն ճիշտ է, այնտեղ դրեք `reviewed = true`․ բազայում այն կստանա `_checked` նշումը։

**Նոր անվանումներ։** `build`-ը առանց թարգմանության անվանումները գրում է `data/interim/untranslated.csv` ֆայլում։ `make translate`-ը դրանք ուղարկում է նույն համակարգչի [LM Studio](https://lmstudio.ai/)-ին (մոդել՝ `translategemma-12b-it`, հասցեն՝ `LMSTUDIO_URL`)։ Արտաքին ծառայություններ չեն օգտագործվում։ Առանց LM Studio-ի քայլը բաց է թողնվում, և անվանումները մնում են հայերեն։ Սկզբում թարգմանվում են ամենահաճախ հանդիպող անվանումները, քայլը կարելի է ընդհատել և նորից գործարկել։ `data/translations/terms.csv`-ում հիմնական բառերն են երեք լեզվով․ պատասխանը, որում դրանցից ոչ մեկը չկա, թարգմանվում է կրկին։

**Բազայում կա մասնավոր անձի անուն։** Ավելացրեք անունը `data/reference/given_names.csv` ֆայլում և գործարկեք `make parse resolve build`։ Կանոնները `src/arm_reg_budgets/people.py` ֆայլում են․ երեք և ավելի լրիվ անուն ունեցող թերթը մարդկանց ցուցակ է և չի բեռնվում, իսկ բյուջեի աղյուսակներում առանձին անունը փոխարինվում է «ֆիզիկական անձ» բառերով։

**Աղյուսակների և սյունակների նկարագրությունները** `data/reference/descriptions.csv` ֆայլում են։ Դրանցից են կազմվում տվյալների բառարանը և բազայի մեկնաբանությունները։

**Նոթբուքերը** ստեղծում է `scripts/generate_notebooks.py`-ը. փոխեք սկրիպտը, ոչ թե `.ipynb` ֆայլերը։ Այնուհետև գործարկեք `make notebooks-generate notebook`։

## Commit-ից առաջ

```bash
make lint test qc
```
