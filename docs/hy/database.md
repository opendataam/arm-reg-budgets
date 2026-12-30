# Տվյալների բազա

[English](../en/database.md) | **Հայերեն** | [Русский](../ru/database.md)

`data/arm_reg_budgets.duckdb`-ը սովորական DuckDB ֆայլ է։ `make decompress` հրամանը վերականգնում է այն սեղմված պատճենից։ Յուրաքանչյուր աղյուսակ և սյունակ նկարագրված է [տվյալների բառարանում](data_dictionary.md), իսկ անգլերեն՝ նաև հենց բազայում (`SELECT * FROM duckdb_columns()`)։

## Կառուցվածք

```
dim_region ── dim_community ──┬── fact_community_execution   համայնքների բյուջեների կատարման հաշվետվություններ
                              ├── fact_community_budget      հաստատված բյուջեներ
                              └── fact_community_indicator   հաստիքներ, աշխատավարձ, պարտքեր, մանկապարտեզներ
           ── dim_institution ─── fact_institution_budget    դպրոցներ, առողջության կենտրոններ, թանգարաններ
           ───────────────────┬── fact_region_execution      հաշվետվությունների «Ընդամենը» տողերը
                              └── fact_region_budget         հենց մարզպետարանը

dim_budget_line, dim_indicator, dim_item, dim_measure, dim_part, dim_statement, dim_document_kind   անվանումներ
meta_document → meta_file → meta_sheet → meta_column                                                աղբյուրներ
raw_cell                                                                                            չճանաչված թերթերի բջիջներ
qc_summary, qc_issue                                                                                ստուգումներ
```

Փաստերի աղյուսակի յուրաքանչյուր տող մեկ թիվ է մեկ բջջից։ `sheet_id`, `row_no` և `col_no` սյունակները տանում են դեպի այդ բջիջը, իսկ `v_source`-ը տալիս է փաստաթղթի վերնագիրն ու հասցեն։

## Բացատրություն պահանջող բանալիներ

**`months`։** Հունվարի 1-ից քանի ամիս է ընդգրկում հաշվետվությունը՝ 3-ը եռամսյակ է, 6-ը՝ կիսամյակ, 12-ը՝ տարի։ Հաշվետվություններն աճողական են։

**`line_code`։** Բյուջետային դասակարգման պաշտոնական կոդը։

| Կոդեր | Նշանակություն |
|---|---|
| `1000`–`1399` | եկամուտներ․ `1100`՝ հարկեր և տուրքեր, `1200`՝ դրամաշնորհներ, `1300`՝ այլ |
| `2000`–`3100` | ծախսերն ըստ գործառույթների՝ կրթություն, մշակույթ, բնակարանային տնտեսություն |
| `4000`–`6000` | ծախսերն ըստ տնտեսագիտական տեսակի՝ աշխատավարձ, ծառայություններ, շինարարություն |
| `8000`–`8999` | պակասուրդը և դրա ֆինանսավորումը |
| `M01`, `M06`, … | առանց պաշտոնական կոդի տողեր՝ սեփական եկամուտներ, տարեսկզբի մնացորդներ |

**`part`։** Համայնքի բյուջեն ունի վարչական մաս (`admin`, ընթացիկ ծախսեր) և ֆոնդային մաս (`fund`, կապիտալ ծախսեր)։ `total`-ը դրանց պարզ գումարը չէ․ մի մասից մյուսը փոխանցված գումարը (տող `1392`) հաշվվում է մեկ անգամ։

**`measure`։** `plan_annual`-ը տարեկան պլանն է, `plan_period`-ը՝ հաշվետու ամիսների պլանը, `actual`-ը՝ փաստացին։ Հաստատությունների հաշվետվություններում կան նաև այլ ցուցանիշներ, օրինակ՝ `cash`, տես `dim_measure`։

**`community_id`։** 2015–2022 թվականներին համայնքները խոշորացվել են։ Բազան պահում է յուրաքանչյուր համայնք այն անվանումով, որն այն ուներ իր ժամանակին։ Խոշորացված համայնքը և նրա նախկին մասերը տարբեր տողեր են․ որը որն է՝ երևում է `dim_community`-ում։

## Դիտումներ

| Դիտում | Ինչի համար է |
|---|---|
| `v_community_summary` | մեկ տող՝ մեկ համայնքի և տարվա համար. եկամուտներ, սեփական եկամուտներ, ծախսեր, պլան և փաստացի |
| `v_community_annual` | բյուջեի բոլոր տողերը՝ տարվա վերջին հաշվետվությունից |
| `v_community_execution` | բյուջեի բոլոր տողերը՝ յուրաքանչյուր հաշվետու ժամանակաշրջանի համար |
| `v_region_execution` | մարզի «Ընդամենը» տողը |
| `v_community_budget` | հաստատված բյուջեներ |
| `v_community_indicator` | հաստիքներ, աշխատավարձ, պարտքեր, մանկապարտեզներ |
| `v_institution_budget` | դպրոցներ և այլ հաստատություններ |
| `v_region_budget` | մարզպետարաններ |
| `v_document`, `v_source`, `v_coverage` | փաստաթղթեր, թվի հասցեն, առկա ժամանակաշրջաններ |

Բոլոր դիտումներում անվանումները երեք լեզվով են՝ `..._hy`, `..._en`, `..._ru`։

## Օրինակներ

Համայնքի եկամուտների կառուցվածքը.

```sql
SELECT line_code, line_hy, part, plan_thousand_amd, actual_thousand_amd
FROM v_community_annual
WHERE community_hy = 'Դիլիջան' AND fiscal_year = 2024 AND classification = 'revenue'
ORDER BY line_code, part;
```

Որտեղից է թիվը.

```sql
SELECT s.url, s.sheet_name, f.row_no, f.col_no, f.value
FROM fact_community_execution f JOIN v_source s USING (sheet_id)
WHERE community_id = 'AM-TV.dilijan' AND fiscal_year = 2024 AND months = 12 AND line_code = '1000' AND part = 'total';
```

Առանց այն հաշվետվությունների, որոնք հակասում են մյուսներին.

```sql
SELECT f.* FROM fact_community_execution f JOIN meta_sheet s USING (sheet_id) WHERE NOT s.suspicious;
```

## Այլ ծրագրեր

`make snapshot`-ը յուրաքանչյուր աղյուսակ և դիտում գրում է `data/parquet/` պանակում։ Այդ ֆայլերն առանց DuckDB-ի կարդում են Pandas-ը, R-ը, Power BI-ը և այլ ծրագրեր։
