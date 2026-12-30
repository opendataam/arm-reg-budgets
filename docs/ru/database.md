# База данных

[English](../en/database.md) | [Հայերեն](../hy/database.md) | **Русский**

`data/arm_reg_budgets.duckdb` — обычный файл DuckDB. Команда `make decompress` восстанавливает его из сжатой копии. Каждая таблица и колонка описана в [словаре данных](data_dictionary.md), а на английском — и в самой базе (`SELECT * FROM duckdb_columns()`).

## Структура

```
dim_region ── dim_community ──┬── fact_community_execution   отчёты об исполнении бюджетов общин
                              ├── fact_community_budget      утверждённые бюджеты
                              └── fact_community_indicator   штат, зарплаты, долги, детские сады
           ── dim_institution ─── fact_institution_budget    школы, медицинские центры, музеи
           ───────────────────┬── fact_region_execution      итоговые строки отчётов
                              └── fact_region_budget         сама администрация марза

dim_budget_line, dim_indicator, dim_item, dim_measure, dim_part, dim_statement, dim_document_kind   названия
meta_document → meta_file → meta_sheet → meta_column                                                источники
raw_cell                                                                                            ячейки нераспознанных листов
qc_summary, qc_issue                                                                                проверки
```

Каждая строка таблицы фактов — одно число из одной ячейки. `sheet_id`, `row_no` и `col_no` ведут к этой ячейке, а `v_source` даёт название и адрес документа.

## Ключи, которые нужно пояснить

**`months`.** Сколько месяцев с 1 января охватывает отчёт: 3 — квартал, 6 — полугодие, 12 — год. Отчёты составлены нарастающим итогом.

**`line_code`.** Официальный код бюджетной классификации.

| Коды | Значение |
|---|---|
| `1000`–`1399` | доходы; `1100` налоги и пошлины, `1200` трансферты, `1300` прочие |
| `2000`–`3100` | расходы по функциям: образование, культура, жильё |
| `4000`–`6000` | расходы по экономическому виду: зарплата, услуги, строительство |
| `8000`–`8999` | дефицит и его финансирование |
| `M01`, `M06`, … | строки без официального кода: собственные доходы, остатки на начало года |

**`part`.** Бюджет общины состоит из административной части (`admin`, текущие расходы) и фондовой (`fund`, капитальные). `total` — не простая их сумма: деньги, переданные из одной части в другую (строка `1392`), учтены один раз.

**`measure`.** `plan_annual` — план на год, `plan_period` — план на отчётные месяцы, `actual` — факт. В отчётах учреждений есть и другие показатели, например `cash`, см. `dim_measure`.

**`community_id`.** В 2015–2022 годах общины укрупняли. База хранит каждую общину под тем названием, которое у неё было в своё время. Укрупнённая община и её прежние части — разные строки. Какая из них какая, видно в `dim_community`.

## Представления

| Представление | Для чего |
|---|---|
| `v_community_summary` | одна строка на общину и год: доходы, собственные доходы, расходы, план и факт |
| `v_community_annual` | все строки бюджета из последнего отчёта каждого года |
| `v_community_execution` | все строки бюджета за каждый отчётный период |
| `v_region_execution` | итоговая строка марза |
| `v_community_budget` | утверждённые бюджеты |
| `v_community_indicator` | штат, зарплаты, долги, детские сады |
| `v_institution_budget` | школы и другие учреждения |
| `v_region_budget` | администрации марзов |
| `v_document`, `v_source`, `v_coverage` | документы, адрес числа, какие периоды есть |

Во всех представлениях названия даны на трёх языках: `..._hy`, `..._en`, `..._ru`.

## Примеры

Структура доходов общины:

```sql
SELECT line_code, line_ru, part, plan_thousand_amd, actual_thousand_amd
FROM v_community_annual
WHERE community_ru = 'Дилижан' AND fiscal_year = 2024 AND classification = 'revenue'
ORDER BY line_code, part;
```

Откуда взято число:

```sql
SELECT s.url, s.sheet_name, f.row_no, f.col_no, f.value
FROM fact_community_execution f JOIN v_source s USING (sheet_id)
WHERE community_id = 'AM-TV.dilijan' AND fiscal_year = 2024 AND months = 12 AND line_code = '1000' AND part = 'total';
```

Без отчётов, которые противоречат остальным:

```sql
SELECT f.* FROM fact_community_execution f JOIN meta_sheet s USING (sheet_id) WHERE NOT s.suspicious;
```

## Другие программы

`make snapshot` записывает каждую таблицу и представление в `data/parquet/`. Эти файлы без DuckDB читают Pandas, R, Power BI и другие программы.
