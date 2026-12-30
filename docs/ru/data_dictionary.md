# Словарь данных

[English](../en/data_dictionary.md) | [Հայերեն](../hy/data_dictionary.md) | **Русский**

Эту страницу создаёт команда `make docs`. Не правьте её вручную.

## Таблицы

### `dim_region`

Марзы (области) Армении, коды ISO 3166-2. Ереван не является марзом и не охвачен

Строк: 10

| Колонка | Тип | Значение |
|---|---|---|
| `region_code` | VARCHAR | Марз, dim_region |
| `site` | VARCHAR | Поддомен mtad.am с официальным сайтом марза |
| `url` | VARCHAR | Адрес на сайте |
| `name_hy` | VARCHAR | Название на армянском |
| `name_en` | VARCHAR | Название на английском |
| `name_ru` | VARCHAR | Название на русском |
| `center_en` | VARCHAR | Центр марза |

### `dim_community`

Общины и населённые пункты из отчётов, включая общины, объединённые в 2015–2022 годах

Строк: 923

| Колонка | Тип | Значение |
|---|---|---|
| `community_id` | VARCHAR | Община, dim_community. Ключ постоянный: код марза и название латиницей |
| `region_code` | VARCHAR | Марз, dim_region |
| `name_hy` | VARCHAR | Название на армянском |
| `name_en` | VARCHAR | Название на английском |
| `name_ru` | VARCHAR | Название на русском |
| `is_town` | BOOLEAN | true для городских общин |
| `territory_code` | VARCHAR | Код ныне существующей общины (как в наборе arm-territories), NULL у объединённых общин |
| `former_names` | VARCHAR | Прежние названия через точку с запятой |

### `dim_budget_line`

Строки официальных форм бюджета общины: 1xxx доходы, 2xxx функциональная, 4xxx–6xxx экономическая классификация, 8xxx финансирование. Коды M.. и коды с + добавлены проектом для строк, которых нет в формах

Строк: 551

| Колонка | Тип | Значение |
|---|---|---|
| `line_code` | VARCHAR | Строка формы бюджета, dim_budget_line |
| `classification` | VARCHAR | revenue, functional, economic, financing или memo |
| `parent_code` | VARCHAR | Вышестоящая строка |
| `level` | INTEGER | Уровень в иерархии, 0 — итог |
| `article_code` | VARCHAR | Код статьи бюджетной классификации, если он есть в форме |
| `name_hy` | VARCHAR | Название на армянском |
| `name_en` | VARCHAR | Название на английском |
| `name_ru` | VARCHAR | Название на русском |

### `dim_measure`

Что показывает сумма: план, факт, остаток

Строк: 16

| Колонка | Тип | Значение |
|---|---|---|
| `measure` | VARCHAR | Что показывает сумма, dim_measure |
| `sort_order` | INTEGER | Порядок для вывода |
| `name_hy` | VARCHAR | Название на армянском |
| `name_en` | VARCHAR | Название на английском |
| `name_ru` | VARCHAR | Название на русском |

### `dim_part`

Части бюджета общины: административная и фондовая

Строк: 3

| Колонка | Тип | Значение |
|---|---|---|
| `part` | VARCHAR | Часть бюджета: total, admin, fund (dim_part) |
| `name_hy` | VARCHAR | Название на армянском |
| `name_en` | VARCHAR | Название на английском |
| `name_ru` | VARCHAR | Название на русском |

### `dim_statement`

Виды финансовых отчётов учреждений

Строк: 9

| Колонка | Тип | Значение |
|---|---|---|
| `statement` | VARCHAR | Вид отчёта, dim_statement |
| `name_hy` | VARCHAR | Название на армянском |
| `name_en` | VARCHAR | Название на английском |
| `name_ru` | VARCHAR | Название на русском |

### `dim_document_kind`

Виды документов по разделу сайта

Строк: 12

| Колонка | Тип | Значение |
|---|---|---|
| `kind` | VARCHAR | Вид документа, dim_document_kind |
| `name_hy` | VARCHAR | Название на армянском |
| `name_en` | VARCHAR | Название на английском |
| `name_ru` | VARCHAR | Название на русском |

### `dim_indicator`

Колонки таблиц общин, которые не являются строками бюджета: штат, зарплаты, долги, недоимка, детские сады. Даты и нумерация из названий убраны

Строк: 454

| Колонка | Тип | Значение |
|---|---|---|
| `indicator_id` | INTEGER | Показатель, dim_indicator. Номера могут измениться при пересборке базы |
| `name_hy` | VARCHAR | Название на армянском |
| `name_en` | VARCHAR | Название на английском |
| `name_ru` | VARCHAR | Название на русском |
| `unit` | VARCHAR | thousand_amd или count, определено по словам названия |
| `translation_method` | VARCHAR | manual (составлен для этой базы ИИ-агентом, который её собрал), dictionary (из родственных баз), place (названия общин), lmstudio_…_checked (машинный перевод локальной моделью, прочитан и принят агентом), lmstudio_… без _checked (никто не читал, возможны ошибки) или NULL, если перевода нет |

### `dim_item`

Строки смет и отчётов учреждений и аппарата губернатора. Варианты написания объединены

Строк: 6 493

| Колонка | Тип | Значение |
|---|---|---|
| `item_id` | INTEGER | Строка отчёта, dim_item. Номера могут измениться при пересборке базы |
| `name_hy` | VARCHAR | Название на армянском |
| `name_en` | VARCHAR | Название на английском |
| `name_ru` | VARCHAR | Название на русском |
| `translation_method` | VARCHAR | manual (составлен для этой базы ИИ-агентом, который её собрал), dictionary (из родственных баз), place (названия общин), lmstudio_…_checked (машинный перевод локальной моделью, прочитан и принят агентом), lmstudio_… без _checked (никто не читал, возможны ошибки) или NULL, если перевода нет |

### `dim_institution`

Учреждения марзового подчинения: школы, медицинские центры, музеи. Английские и русские названия построены по правилам

Строк: 2 012

| Колонка | Тип | Значение |
|---|---|---|
| `institution_id` | VARCHAR | Учреждение, dim_institution |
| `region_code` | VARCHAR | Марз, dim_region |
| `name_hy` | VARCHAR | Название на армянском |
| `name_en` | VARCHAR | Название на английском |
| `name_ru` | VARCHAR | Название на русском |
| `institution_type` | VARCHAR | Тип: Secondary School, Primary Health Care Centre и так далее |
| `institution_key` | VARCHAR | Ключ, который объединяет варианты написания: место и имя, тип, номер |

### `meta_document`

Все документы из бюджетных разделов сайтов. in_scope = false: решения советов и отчёты не о бюджете, они внесены в каталог, но не скачаны

Строк: 32 812

| Колонка | Тип | Значение |
|---|---|---|
| `document_id` | VARCHAR | Документ, meta_document (сайт и хеш адреса) |
| `region_code` | VARCHAR | Марз, dim_region |
| `kind` | VARCHAR | Вид документа, dim_document_kind |
| `in_scope` | BOOLEAN | Документ о финансах, он запрошен с сайта |
| `title_hy` | VARCHAR | Заголовок в источнике |
| `label_en` | VARCHAR | Описание из вида, марза, общины и периода, а не перевод заголовка |
| `label_ru` | VARCHAR | То же на русском |
| `page_title_hy` | VARCHAR | Заголовок страницы |
| `url` | VARCHAR | Адрес на сайте |
| `page_url` | VARCHAR | Адрес страницы |
| `extension` | VARCHAR | Расширение в адресе |
| `format` | VARCHAR | Формат по содержимому: xls, xlsx, doc, docx, pdf, zip… |
| `http_status` | INTEGER | 200 — скачан, 404 — битая ссылка на сайте, NULL — не запрашивался |
| `bytes` | BIGINT | Размер в байтах |
| `sha256` | VARCHAR | SHA-256 файла |
| `server_date` | DATE | Дата файла на сервере, только если в заголовке нет года |

### `meta_document_link`

Страницы, где опубликован документ: на один документ могут ссылаться несколько страниц

Строк: 34 886

| Колонка | Тип | Значение |
|---|---|---|
| `document_id` | VARCHAR | Документ, meta_document (сайт и хеш адреса) |
| `kind` | VARCHAR | Вид документа, dim_document_kind |
| `page_url` | VARCHAR | Адрес страницы |
| `page_title_hy` | VARCHAR | Заголовок страницы |
| `title_hy` | VARCHAR | Заголовок в источнике |
| `position` | INTEGER | Порядок ссылки на странице |

### `meta_file`

Файлы: документы и содержимое архивов (file_id = document_id/номер)

Строк: 23 045

| Колонка | Тип | Значение |
|---|---|---|
| `file_id` | VARCHAR | Файл, meta_file |
| `document_id` | VARCHAR | Документ, meta_document (сайт и хеш адреса) |
| `member_name` | VARCHAR | Путь внутри архива |
| `format` | VARCHAR | Формат по содержимому: xls, xlsx, doc, docx, pdf, zip… |
| `bytes` | BIGINT | Размер в байтах |
| `sha256` | VARCHAR | SHA-256 файла |
| `status` | VARCHAR | Результат чтения |
| `sheet_count` | INTEGER | Число листов или таблиц |
| `page_count` | INTEGER | Число страниц, PDF |
| `text_layer` | VARCHAR | Для PDF: armenian, garbled (шрифт без Unicode) или none (скан) |
| `error` | VARCHAR | Почему файл не прочитан |

### `meta_sheet`

Листы книг и таблицы файлов Word и PDF со всем, что проект о них решил

Строк: 48 921

| Колонка | Тип | Значение |
|---|---|---|
| `sheet_id` | VARCHAR | Лист источника, meta_sheet (file_id#номер листа) |
| `file_id` | VARCHAR | Файл, meta_file |
| `document_id` | VARCHAR | Документ, meta_document (сайт и хеш адреса) |
| `sheet_no` | INTEGER | Номер листа в файле, с 1 |
| `sheet_name` | VARCHAR | Название листа |
| `title_hy` | VARCHAR | Заголовок в источнике |
| `form` | VARCHAR | Распознанная форма: community_matrix, community_indicator, community_budget, item_table, institution_matrix, other, text, empty, hidden, personal_data |
| `classification` | VARCHAR | revenue, functional, economic, financing или memo |
| `unit` | VARCHAR | Единица: thousand_amd, million_amd, amd, usd, count, percent, year или unknown |
| `region_code` | VARCHAR | Марз, dim_region |
| `fiscal_year` | INTEGER | Бюджетный год |
| `months` | INTEGER | Сколько месяцев охватывает отчёт: 3 — первый квартал, 12 — весь год |
| `as_of_date` | DATE | Последний день отчётного периода |
| `period_rule` | VARCHAR | Как определён период. agreed: заголовки документа и листа совпали, heading или title: известен только один, title_differs: заголовок листа не обновили, heading_differs: взят заголовок листа, stale_sheet: старый лист, забытый в книге, other_marz: лист другого марза, page_or_cover: со страницы или обложки, server_date: год взят из даты файла |
| `source_rank` | INTEGER | Если одну цифру дают несколько листов, побеждает высший ранг: 3 — совпадение, 2 — один источник, 1 — решённый спор, 0 — старый лист, −1 — лист другого марза |
| `community_id` | VARCHAR | Община, dim_community. Ключ постоянный: код марза и название латиницей |
| `institution_id` | VARCHAR | Учреждение, dim_institution |
| `statement` | VARCHAR | Вид отчёта, dim_statement |
| `version` | VARCHAR | initial (первая редакция), amended (в заголовке сказано об изменении или уточнении) или execution (в форме есть фактические данные) |
| `target` | VARCHAR | Таблица фактов со значениями листа, raw_cell или NULL, если значения не загружены |
| `status` | VARCHAR | loaded или причина, почему не загружен: duplicate, stale_copy, foreign_template, personal_data, unstructured, double_breakdown, no_period, no_communities, text, empty, hidden |
| `value_count` | INTEGER | Число распознанных сумм |
| `suspicious` | BOOLEAN | Отчёт противоречит другим отчётам года: итог марза падает, хотя отчёты составлены нарастающим итогом. Числа загружены, но v_community_annual их пропускает |

### `meta_column`

Исходные заголовки колонок в таблицах общин и то, как они поняты

Строк: 214 427

| Колонка | Тип | Значение |
|---|---|---|
| `sheet_id` | VARCHAR | Лист источника, meta_sheet (file_id#номер листа) |
| `col_no` | INTEGER | Колонка листа, с 1 |
| `label_hy` | VARCHAR | Заголовок колонки в источнике |
| `line_code` | VARCHAR | Строка формы бюджета, dim_budget_line |
| `part` | VARCHAR | Часть бюджета: total, admin, fund (dim_part) |
| `measure` | VARCHAR | Что показывает сумма, dim_measure |
| `column_year` | INTEGER | Год, названный в заголовке колонки |

### `meta_build`

Дата сбора, версии и счётчики сборки

Строк: 2

| Колонка | Тип | Значение |
|---|---|---|
| `key` | VARCHAR | Название свойства |
| `value` | VARCHAR | Опубликованная сумма |

### `fact_community_execution`

Исполнение бюджетов общин по строкам бюджета нарастающим итогом с 1 января. Тысячи драмов. Нулевые значения не хранятся

Строк: 2 483 222

| Колонка | Тип | Значение |
|---|---|---|
| `region_code` | VARCHAR | Марз, dim_region |
| `community_id` | VARCHAR | Община, dim_community. Ключ постоянный: код марза и название латиницей |
| `fiscal_year` | INTEGER | Бюджетный год |
| `months` | INTEGER | Сколько месяцев охватывает отчёт: 3 — первый квартал, 12 — весь год |
| `as_of_date` | DATE | Последний день отчётного периода |
| `line_code` | VARCHAR | Строка формы бюджета, dim_budget_line |
| `part` | VARCHAR | Часть бюджета: total, admin, fund (dim_part) |
| `measure` | VARCHAR | Что показывает сумма, dim_measure |
| `value` | DOUBLE | Опубликованная сумма |
| `sheet_id` | VARCHAR | Лист источника, meta_sheet (file_id#номер листа) |
| `row_no` | INTEGER | Строка листа, с 1 |
| `col_no` | INTEGER | Колонка листа, с 1 |

### `fact_region_execution`

Итоговые строки тех же таблиц, как они напечатаны в источнике. Не складывайте их со строками общин. Тысячи драмов

Строк: 117 752

| Колонка | Тип | Значение |
|---|---|---|
| `region_code` | VARCHAR | Марз, dim_region |
| `fiscal_year` | INTEGER | Бюджетный год |
| `months` | INTEGER | Сколько месяцев охватывает отчёт: 3 — первый квартал, 12 — весь год |
| `as_of_date` | DATE | Последний день отчётного периода |
| `line_code` | VARCHAR | Строка формы бюджета, dim_budget_line |
| `part` | VARCHAR | Часть бюджета: total, admin, fund (dim_part) |
| `measure` | VARCHAR | Что показывает сумма, dim_measure |
| `value` | DOUBLE | Опубликованная сумма |
| `sheet_id` | VARCHAR | Лист источника, meta_sheet (file_id#номер листа) |
| `row_no` | INTEGER | Строка листа, с 1 |
| `col_no` | INTEGER | Колонка листа, с 1 |

### `fact_community_indicator`

Штат, фонд оплаты труда, долги, недоимка, детские сады и другие колонки без строки бюджета. Единица указана в dim_indicator

Строк: 217 994

| Колонка | Тип | Значение |
|---|---|---|
| `region_code` | VARCHAR | Марз, dim_region |
| `community_id` | VARCHAR | Община, dim_community. Ключ постоянный: код марза и название латиницей |
| `fiscal_year` | INTEGER | Бюджетный год |
| `months` | INTEGER | Сколько месяцев охватывает отчёт: 3 — первый квартал, 12 — весь год |
| `as_of_date` | DATE | Последний день отчётного периода |
| `indicator_id` | INTEGER | Показатель, dim_indicator. Номера могут измениться при пересборке базы |
| `reference_year` | INTEGER | Год, названный в заголовке колонки, например год долга |
| `part` | VARCHAR | Часть бюджета: total, admin, fund (dim_part) |
| `measure` | VARCHAR | Что показывает сумма, dim_measure |
| `value` | DOUBLE | Опубликованная сумма |
| `sheet_id` | VARCHAR | Лист источника, meta_sheet (file_id#номер листа) |
| `row_no` | INTEGER | Строка листа, с 1 |
| `col_no` | INTEGER | Колонка листа, с 1 |

### `fact_community_budget`

Утверждённые бюджеты отдельных общин (шесть разделов официальной формы). Тысячи драмов

Строк: 412 806

| Колонка | Тип | Значение |
|---|---|---|
| `region_code` | VARCHAR | Марз, dim_region |
| `community_id` | VARCHAR | Община, dim_community. Ключ постоянный: код марза и название латиницей |
| `fiscal_year` | INTEGER | Бюджетный год |
| `months` | INTEGER | Сколько месяцев охватывает отчёт: 3 — первый квартал, 12 — весь год |
| `version` | VARCHAR | initial (первая редакция), amended (в заголовке сказано об изменении или уточнении) или execution (в форме есть фактические данные) |
| `line_code` | VARCHAR | Строка формы бюджета, dim_budget_line |
| `article_code` | VARCHAR | Экономическая статья в разделе 6, где функциональные строки разбиты по статьям. В других разделах NULL |
| `part` | VARCHAR | Часть бюджета: total, admin, fund (dim_part) |
| `measure` | VARCHAR | Что показывает сумма, dim_measure |
| `value` | DOUBLE | Опубликованная сумма |
| `sheet_id` | VARCHAR | Лист источника, meta_sheet (file_id#номер листа) |
| `row_no` | INTEGER | Строка листа, с 1 |
| `col_no` | INTEGER | Колонка листа, с 1 |

### `fact_institution_budget`

Сметы и финансовые отчёты школ, медицинских центров и других учреждений марзов. Порядок строк: sheet_id, row_no

Строк: 1 241 081

| Колонка | Тип | Значение |
|---|---|---|
| `region_code` | VARCHAR | Марз, dim_region |
| `institution_id` | VARCHAR | NULL, если на листе не названо учреждение или это сводка по всем учреждениям марза |
| `fiscal_year` | INTEGER | Бюджетный год |
| `months` | INTEGER | Сколько месяцев охватывает отчёт: 3 — первый квартал, 12 — весь год |
| `statement` | VARCHAR | Вид отчёта, dim_statement |
| `item_id` | INTEGER | Строка отчёта, dim_item. Номера могут измениться при пересборке базы |
| `article_code` | VARCHAR | Код экономической статьи, напечатанный в строке |
| `item_no` | VARCHAR | Номер строки, как он напечатан |
| `measure` | VARCHAR | Что показывает сумма, dim_measure |
| `value` | DOUBLE | Опубликованная сумма |
| `unit` | VARCHAR | Единица, указанная на листе: thousand_amd, million_amd, amd или unknown (тогда обычно тысячи драмов) |
| `sheet_id` | VARCHAR | Лист источника, meta_sheet (file_id#номер листа) |
| `row_no` | INTEGER | Строка листа, с 1 |
| `col_no` | INTEGER | Колонка листа, с 1 |

### `fact_region_budget`

Средства госбюджета у аппарата губернатора: заявки, распределение по программам, отчёты о финансировании. Единицы различаются по колонкам

Строк: 44 604

| Колонка | Тип | Значение |
|---|---|---|
| `region_code` | VARCHAR | Марз, dim_region |
| `kind` | VARCHAR | Вид документа, dim_document_kind |
| `fiscal_year` | INTEGER | Бюджетный год |
| `months` | INTEGER | Сколько месяцев охватывает отчёт: 3 — первый квартал, 12 — весь год |
| `item_id` | INTEGER | Строка отчёта, dim_item. Номера могут измениться при пересборке базы |
| `article_code` | VARCHAR | Код экономической статьи, напечатанный в строке |
| `program_code` | VARCHAR | Код программы госбюджета, напечатанный в строке |
| `item_no` | VARCHAR | Номер строки, как он напечатан |
| `measure` | VARCHAR | Что показывает сумма, dim_measure |
| `column_year` | INTEGER | Год, названный в заголовке колонки |
| `column_label_hy` | VARCHAR | Заголовок колонки в источнике |
| `value` | DOUBLE | Опубликованная сумма |
| `unit` | VARCHAR | Единица: thousand_amd, million_amd, amd, usd, count, percent, year или unknown |
| `sheet_id` | VARCHAR | Лист источника, meta_sheet (file_id#номер листа) |
| `row_no` | INTEGER | Строка листа, с 1 |
| `col_no` | INTEGER | Колонка листа, с 1 |

### `raw_cell`

Ячейки листов, форма которых не распознана: штатные расписания, расчёты среднесрочной программы, приложения. Не переведены

Строк: 2 769 611

| Колонка | Тип | Значение |
|---|---|---|
| `sheet_id` | VARCHAR | Лист источника, meta_sheet (file_id#номер листа) |
| `row_no` | INTEGER | Строка листа, с 1 |
| `col_no` | INTEGER | Колонка листа, с 1 |
| `text_hy` | VARCHAR | Текст ячейки |
| `number` | DOUBLE | Число в ячейке |

### `qc_issue`

Замечания автоматических проверок. Числа не исправляются, источники приводятся как есть

Строк: 5 361

| Колонка | Тип | Значение |
|---|---|---|
| `check_name` | VARCHAR | Название проверки, qc_summary |
| `severity` | VARCHAR | info, warning или error |
| `region_code` | VARCHAR | Марз, dim_region |
| `sheet_id` | VARCHAR | Лист источника, meta_sheet (file_id#номер листа) |
| `subject` | VARCHAR | О чём замечание: община, год, месяцы, строка |
| `expected` | DOUBLE | Значение, которого ждала проверка |
| `found` | DOUBLE | Значение в источнике |

### `qc_summary`

Итоги автоматических проверок

Строк: 15

| Колонка | Тип | Значение |
|---|---|---|
| `check_name` | VARCHAR | Название проверки, qc_summary |
| `checked` | BIGINT | Сколько случаев проверено |
| `passed` | BIGINT | Сколько случаев прошло |
| `description_hy` | VARCHAR | Что проверяется, на армянском |
| `description_en` | VARCHAR | Что проверяется, на английском |
| `description_ru` | VARCHAR | Что проверяется, на русском |

## Представления

### `v_community_execution`

fact_community_execution с названиями на трёх языках

Колонки: `region_code`, `region_hy`, `region_en`, `region_ru`, `community_id`, `community_hy`, `community_en`, `community_ru`, `is_town`, `fiscal_year`, `months`, `as_of_date`, `classification`, `line_code`, `parent_code`, `level`, `line_hy`, `line_en`, `line_ru`, `part`, `part_hy`, `part_en`, `part_ru`, `measure`, `measure_hy`, `measure_en`, `measure_ru`, `value_thousand_amd`, `sheet_id`, `row_no`, `col_no`.

### `v_region_execution`

Итоги марзов, как они напечатаны в отчётах, с названиями

Колонки: `region_code`, `region_hy`, `region_en`, `region_ru`, `fiscal_year`, `months`, `as_of_date`, `classification`, `line_code`, `parent_code`, `level`, `line_hy`, `line_en`, `line_ru`, `part`, `measure`, `measure_hy`, `measure_en`, `measure_ru`, `value_thousand_amd`, `sheet_id`, `row_no`, `col_no`.

### `v_community_annual`

Последний отчёт каждого марза за каждый год: годовой план и факт рядом. months = 12 означает полный год. Отчёты, которые противоречат остальным (meta_sheet.suspicious), пропущены

Колонки: `region_code`, `region_hy`, `region_en`, `region_ru`, `community_id`, `community_hy`, `community_en`, `community_ru`, `is_town`, `fiscal_year`, `months`, `as_of_date`, `classification`, `line_code`, `line_hy`, `line_en`, `line_ru`, `part`, `plan_thousand_amd`, `actual_thousand_amd`.

### `v_community_summary`

Одна строка на общину и год из последнего отчёта, тысячи драмов: доходы, собственные доходы, расходы и две их части

Колонки: `region_code`, `region_hy`, `region_en`, `region_ru`, `community_id`, `community_hy`, `community_en`, `community_ru`, `is_town`, `fiscal_year`, `revenue_months`, `expenditure_months`, `revenue_plan`, `revenue_actual`, `own_revenue_actual`, `expenditure_plan`, `expenditure_actual`, `administrative_expenditure_actual`, `fund_expenditure_actual`.

### `v_community_indicator`

fact_community_indicator с названиями на трёх языках

Колонки: `region_code`, `region_hy`, `region_en`, `region_ru`, `community_id`, `community_hy`, `community_en`, `community_ru`, `fiscal_year`, `months`, `as_of_date`, `indicator_id`, `indicator_hy`, `indicator_en`, `indicator_ru`, `unit`, `reference_year`, `part`, `measure`, `value`, `sheet_id`, `row_no`, `col_no`.

### `v_community_budget`

fact_community_budget с названиями на трёх языках

Колонки: `region_code`, `region_hy`, `region_en`, `region_ru`, `community_id`, `community_hy`, `community_en`, `community_ru`, `fiscal_year`, `months`, `version`, `classification`, `line_code`, `parent_code`, `level`, `line_hy`, `line_en`, `line_ru`, `article_code`, `part`, `measure`, `value_thousand_amd`, `sheet_id`, `row_no`, `col_no`.

### `v_institution_budget`

fact_institution_budget с названиями на трёх языках и значением, пересчитанным в тысячи драмов

Колонки: `region_code`, `region_hy`, `region_en`, `region_ru`, `institution_id`, `institution_hy`, `institution_en`, `institution_ru`, `institution_type`, `fiscal_year`, `months`, `statement`, `statement_hy`, `statement_en`, `statement_ru`, `item_id`, `item_hy`, `item_en`, `item_ru`, `article_code`, `item_no`, `measure`, `measure_hy`, `measure_en`, `measure_ru`, `value`, `unit`, `value_thousand_amd`, `suspicious`, `sheet_id`, `row_no`, `col_no`.

### `v_region_budget`

fact_region_budget с названиями на трёх языках

Колонки: `region_code`, `region_hy`, `region_en`, `region_ru`, `kind`, `kind_hy`, `kind_en`, `kind_ru`, `fiscal_year`, `months`, `item_id`, `item_hy`, `item_en`, `item_ru`, `article_code`, `program_code`, `item_no`, `measure`, `column_year`, `column_label_hy`, `value`, `unit`, `sheet_id`, `row_no`, `col_no`.

### `v_document`

Каталог документов с числом загруженных листов

Колонки: `document_id`, `region_code`, `region_hy`, `region_en`, `region_ru`, `kind`, `kind_hy`, `kind_en`, `kind_ru`, `in_scope`, `title_hy`, `label_en`, `label_ru`, `url`, `http_status`, `format`, `bytes`, `sheets`, `loaded_sheets`.

### `v_source`

От sheet_id любой таблицы фактов к документу на сайте

Колонки: `sheet_id`, `sheet_name`, `sheet_title_hy`, `member_name`, `document_id`, `document_title_hy`, `label_en`, `label_ru`, `url`.

### `v_coverage`

Какие годы и периоды есть для каждого марза и набора данных

Колонки: `region_code`, `region_hy`, `region_en`, `region_ru`, `dataset`, `fiscal_year`, `periods`, `facts`.
