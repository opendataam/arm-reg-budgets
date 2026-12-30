# Сопровождение

[English](../en/maintenance.md) | [Հայերեն](../hy/maintenance.md) | **Русский**

## Обновление данных

```bash
make catalog fetch    # только новые ссылки и новые файлы
make update           # всё остальное, до сжатой копии
make qc               # посмотреть проверки
```

Новый месяц занимает несколько минут. Первое полное скачивание идёт один-два часа, потому что сайты медленные, и занимает 7 ГБ. `fetch` продолжает с места остановки: файлы, которые уже лежат в `data/raw/files/`, повторно не скачиваются. Если часть загрузок оборвалась, запустите его ещё раз.

В коммит входят `data/catalog/`, `data/translations/`, `docs/` и `data/arm_reg_budgets.duckdb.zst`.

## Шаги

| Шаг | Читает | Записывает |
|---|---|---|
| `catalog` | сайты | `data/catalog/documents.json.gz` |
| `fetch` | каталог | `data/raw/files/`, `data/catalog/files.json`, `members.json` |
| `extract` | файлы | `data/interim/cells/`, `data/catalog/extraction.json` |
| `parse` | ячейки | `data/interim/parsed/`: форма каждого листа и его числа |
| `resolve` | разобранные листы | `data/interim/resolved/`: марз, период, община, учреждение |
| `build` | всё перечисленное, `data/reference/`, `data/translations/`, `sql/` | `data/arm_reg_budgets.duckdb` |
| `translate` | `data/interim/untranslated.csv` | `data/translations/labels.csv` |
| `docs` | база | создаваемые страницы и блоки в `docs/` и файлах README |
| `snapshot` | база | `data/arm_reg_budgets.duckdb.zst`, `data/parquet/`, `data/release/` |

После правки разбора начинайте с `parse`, после правки `data/reference/` или `sql/` — с `build`. Каждый из них занимает около минуты.

## Частые задачи

**Община не распознана.** Такие названия перечисляет проверка `unmatched_name`. Добавьте вариант написания в `data/reference/community_aliases.csv` и выполните `make resolve build`.

**Новая община.** Добавьте строку с названиями на трёх языках в `data/reference/communities.csv`.

**Новая форма таблицы.** Найдите листы: `SELECT * FROM meta_sheet WHERE status = 'unstructured'`. Их ячейки лежат в `raw_cell`. Код разбора — в `src/arm_reg_budgets/parsers/`: `matrix.py` (общины в строках), `lineform.py` (бюджет одной общины), `items.py` (сметы и отчёты). Добавьте в `tests/` тест с маленькой таблицей.

**Неверный перевод.** Добавьте правильный в `data/translations/overrides.csv` с `reviewed = true`. Он важнее словаря и машинного перевода. Если машинный перевод в `labels.csv` прочитан и верен, поставьте там `reviewed = true`: в базе он получит пометку `_checked`.

**Новые названия.** `build` записывает названия без перевода в `data/interim/untranslated.csv`. `make translate` отправляет их в [LM Studio](https://lmstudio.ai/) на этом же компьютере (модель `translategemma-12b-it`, адрес в `LMSTUDIO_URL`). Внешние сервисы не используются. Без LM Studio шаг пропускается, и названия остаются на армянском. Сначала переводятся самые частые названия, шаг можно прервать и запустить снова. В `data/translations/terms.csv` лежат ключевые слова на трёх языках: ответ, в котором нет ни одного из нужных слов, переводится заново.

**В базе осталось имя частного лица.** Добавьте имя в `data/reference/given_names.csv` и выполните `make parse resolve build`. Правила лежат в `src/arm_reg_budgets/people.py`: лист с тремя и более полными именами считается списком людей и не загружается, а в бюджетных таблицах отдельное имя заменяется на «ֆիզիկական անձ».

**Описания таблиц и колонок** лежат в `data/reference/descriptions.csv`. Из них собираются словарь данных и комментарии в базе.

**Тетрадки** создаёт `scripts/generate_notebooks.py`: правьте скрипт, а не файлы `.ipynb`. Затем выполните `make notebooks-generate notebook`.

## Перед коммитом

```bash
make lint test qc
```
