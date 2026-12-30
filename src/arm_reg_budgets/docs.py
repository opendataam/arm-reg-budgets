"""Generated parts of the documentation, in three languages.

docs/<lang>/data_dictionary.md     tables, views and columns from data/reference/descriptions.csv and the database
docs/<lang>/inventory.md           what is collected: documents by marz and kind, years of every dataset, unreadable files
blocks between <!-- begin:NAME --> and <!-- end:NAME --> in README*.md and docs/<lang>/*.md: counters, coverage, checks
"""

import logging

import duckdb

from . import config
from .catalog import read_reference

log = logging.getLogger(__name__)

LANGS = ("en", "hy", "ru")
README = {"en": "README.md", "hy": "README.hy.md", "ru": "README.ru.md"}
SWITCH = {"en": "English", "hy": "Հայերեն", "ru": "Русский"}
GENERATED = {
    "en": "This page is written by `make docs`. Do not edit it by hand.",
    "hy": "Այս էջը ստեղծում է `make docs` հրամանը։ Մի խմբագրեք այն ձեռքով։",
    "ru": "Эту страницу создаёт команда `make docs`. Не правьте её вручную.",
}
T = {
    "dictionary": ("Data dictionary", "Տվյալների բառարան", "Словарь данных"),
    "inventory": ("What is collected", "Ինչ է հավաքված", "Что собрано"),
    "tables": ("Tables", "Աղյուսակներ", "Таблицы"),
    "views": ("Views", "Դիտումներ (views)", "Представления"),
    "column": ("Column", "Սյունակ", "Колонка"),
    "type": ("Type", "Տիպ", "Тип"),
    "meaning": ("Meaning", "Նշանակություն", "Значение"),
    "rows": ("Rows", "Տողեր", "Строк"),
    "columns": ("Columns", "Սյունակներ", "Колонки"),
    "marz": ("Marz", "Մարզ", "Марз"),
    "kind": ("Kind", "Տեսակ", "Вид"),
    "links": ("Links", "Հղումներ", "Ссылок"),
    "in_scope": ("Financial", "Ֆինանսական", "Финансовых"),
    "downloaded": ("Downloaded", "Ներբեռնված", "Скачано"),
    "dead": ("Dead links", "Չաշխատող հղումներ", "Битых ссылок"),
    "loaded": ("Sheets loaded", "Բեռնված թերթեր", "Загружено листов"),
    "total": ("Total", "Ընդամենը", "Всего"),
    "by_marz": ("Documents by marz", "Փաստաթղթերն ըստ մարզերի", "Документы по марзам"),
    "by_kind": ("Documents by kind", "Փաստաթղթերն ըստ տեսակների", "Документы по видам"),
    "coverage": ("Years and periods", "Տարիներ և ժամանակաշրջաններ", "Годы и периоды"),
    "coverage_note": (
        "The number is how many reporting periods of the year are in the database. An empty cell means that the marz has not published such documents or that they are not readable.",
        "Թիվը ցույց է տալիս, թե տարվա քանի հաշվետու ժամանակաշրջան կա բազայում։ Դատարկ վանդակը նշանակում է, որ մարզը նման փաստաթղթեր չի հրապարակել կամ դրանք ընթեռնելի չեն։",
        "Число показывает, сколько отчётных периодов года есть в базе. Пустая ячейка означает, что марз таких документов не публиковал или их нельзя прочитать.",
    ),
    "statuses": ("What happened to the sheets", "Ինչ եղավ թերթերի հետ", "Что стало с листами"),
    "status": ("Status", "Կարգավիճակ", "Статус"),
    "sheets": ("Sheets", "Թերթեր", "Листов"),
    "unread": ("Files that could not be read", "Չկարդացված ֆայլեր", "Файлы, которые не удалось прочитать"),
    "file": ("File", "Ֆայլ", "Файл"),
    "reason": ("Reason", "Պատճառ", "Причина"),
    "check": ("Check", "Ստուգում", "Проверка"),
    "checked": ("Checked", "Ստուգված", "Проверено"),
    "passed": ("Passed", "Հաջող", "Прошло"),
    "dataset": ("Dataset", "Տվյալների հավաքածու", "Набор данных"),
    "facts": ("Figures", "Թվեր", "Чисел"),
    "years": ("Years", "Տարիներ", "Годы"),
    "marzes": ("Marzes", "Մարզեր", "Марзов"),
}
DATASETS = (
    ("community_execution", "fact_community_execution", ("Execution of community budgets", "Համայնքների բյուջեների կատարում", "Исполнение бюджетов общин")),
    ("community_budget", "fact_community_budget", ("Approved community budgets", "Համայնքների հաստատված բյուջեներ", "Утверждённые бюджеты общин")),
    ("community_indicator", "fact_community_indicator", ("Staff, wages, debts, kindergartens", "Հաստիքներ, աշխատավարձ, պարտքեր, մանկապարտեզներ", "Штат, зарплаты, долги, детские сады")),
    ("institution_budget", "fact_institution_budget", ("Schools and other institutions", "Դպրոցներ և այլ հաստատություններ", "Школы и другие учреждения")),
    ("region_budget", "fact_region_budget", ("Administrations of the marzes", "Մարզպետարաններ", "Администрации марзов")),
)
STATUSES = {
    "loaded": ("figures are in the fact tables", "թվերը փաստերի աղյուսակներում են", "числа в таблицах фактов"),
    "unstructured": ("the form is not recognised, cells are in raw_cell", "ձևը չի ճանաչվել, բջիջները raw_cell-ում են", "форма не распознана, ячейки в raw_cell"),
    "duplicate": ("the same table is published twice", "նույն աղյուսակը հրապարակված է երկու անգամ", "та же таблица опубликована дважды"),
    "empty": ("no data", "տվյալներ չկան", "нет данных"),
    "text": ("text without a table of figures", "տեքստ՝ առանց թվային աղյուսակի", "текст без таблицы с числами"),
    "foreign_template": ("a sheet of another marz left in the workbook", "գրքում մնացած այլ մարզի թերթ", "лист другого марза, забытый в книге"),
    "personal_data": ("lists of people, not loaded", "մարդկանց ցուցակներ, չեն բեռնվում", "списки людей, не загружаются"),
    "stale_copy": ("an old report left in the workbook", "գրքում մնացած հին հաշվետվություն", "старый отчёт, забытый в книге"),
    "double_breakdown": ("the same money by former communities, cells are in raw_cell", "նույն գումարը՝ ըստ նախկին համայնքների, բջիջները raw_cell-ում են", "те же деньги по прежним общинам, ячейки в raw_cell"),
    "no_communities": ("no known community in the table", "աղյուսակում ծանոթ համայնք չկա", "в таблице нет известных общин"),
    "no_period": ("the year is unknown", "տարին անհայտ է", "год неизвестен"),
    "hidden": ("a hidden sheet", "թաքնված թերթ", "скрытый лист"),
}


def t(key: str, lang: str) -> str:
    return T[key][LANGS.index(lang)]


def number(value) -> str:
    return "" if value is None else f"{value:,}".replace(",", " ")


def cell(value) -> str:
    return ("" if value is None else number(value) if isinstance(value, int) else str(value)).replace("|", "\\|").replace("\n", " ")


def table(head: list[str], rows: list) -> str:
    align = ["---:" if rows and all(isinstance(r[i], (int, type(None))) for r in rows) else "---" for i in range(len(head))]
    lines = ["| " + " | ".join(head) + " |", "|" + "|".join(align) + "|"]
    return "\n".join(lines + ["| " + " | ".join(map(cell, row)) + " |" for row in rows])


def switch(lang: str, page: str) -> str:
    return " | ".join(f"**{SWITCH[x]}**" if x == lang else f"[{SWITCH[x]}](../{x}/{page})" for x in LANGS)


def write_page(lang: str, page: str, parts: list[str]) -> None:
    path = config.DOCS_DIR / lang / page
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n\n".join(parts) + "\n", encoding="utf-8", newline="\n")


def dictionary(con: duckdb.DuckDBPyConnection, lang: str) -> None:
    texts = {(row["object"], row["column"]): row[lang] for row in read_reference("descriptions.csv")}
    parts = [f"# {t('dictionary', lang)}", switch(lang, "data_dictionary.md"), GENERATED[lang]]
    objects = con.execute("SELECT table_name, table_type FROM information_schema.tables WHERE table_schema = 'main'").fetchall()
    order = {name: n for n, name in enumerate(dict.fromkeys(row["object"] for row in read_reference("descriptions.csv")))}
    for title, kind in (("tables", "BASE TABLE"), ("views", "VIEW")):
        parts.append(f"## {t(title, lang)}")
        for name, _ in sorted((o for o in objects if o[1] == kind), key=lambda o: order.get(o[0], 999)):
            columns = con.execute("SELECT column_name, data_type FROM information_schema.columns WHERE table_name = ? ORDER BY ordinal_position", [name]).fetchall()
            parts += [f"### `{name}`", texts.get((name, ""), "")]
            if kind == "VIEW":
                # columns of the views repeat the tables: the list of names is enough
                parts.append(f"{t('columns', lang)}: " + ", ".join(f"`{c}`" for c, _ in columns) + ".")
                continue
            rows, = con.execute(f"SELECT count(*) FROM {name}").fetchall()[0]
            parts.append(f"{t('rows', lang)}: {number(rows)}")
            parts.append(table([t("column", lang), t("type", lang), t("meaning", lang)], [[f"`{c}`", kind_, texts.get((name, c)) or texts.get(("*", c), "")] for c, kind_ in columns]))
    write_page(lang, "data_dictionary.md", parts)


def documents(con: duckdb.DuckDBPyConnection, lang: str, column: str) -> str:
    rows = con.execute(f"""
        SELECT {column}_{lang}, count(*), count(*) FILTER (WHERE in_scope), count(*) FILTER (WHERE in_scope AND http_status = 200), count(*) FILTER (WHERE in_scope AND http_status = 404),
               coalesce(sum(loaded_sheets), 0)::BIGINT FROM v_document GROUP BY 1 ORDER BY 3 DESC""").fetchall()
    rows.append((f"**{t('total', lang)}**", *(sum(r[i] for r in rows) for i in range(1, 6))))
    head = [t("marz" if column == "region" else "kind", lang), *(t(k, lang) for k in ("links", "in_scope", "downloaded", "dead", "loaded"))]
    return table(head, rows)


def coverage(con: duckdb.DuckDBPyConnection, lang: str, dataset: str) -> str:
    found = con.execute(f"SELECT region_{lang}, fiscal_year, periods FROM v_coverage WHERE dataset = ? AND fiscal_year BETWEEN 2012 AND 2027", [dataset]).fetchall()
    years = sorted({y for _, y, _ in found})
    periods = {(r, y): p for r, y, p in found}
    names = [r for r, in con.execute(f"SELECT name_{lang} FROM dim_region ORDER BY 1").fetchall()]
    return table([t("marz", lang), *map(str, years)], [[name, *(periods.get((name, y)) for y in years)] for name in names])


def inventory(con: duckdb.DuckDBPyConnection, lang: str) -> None:
    parts = [f"# {t('inventory', lang)}", switch(lang, "inventory.md"), GENERATED[lang], f"## {t('by_marz', lang)}", documents(con, lang, "region"), f"## {t('by_kind', lang)}", documents(con, lang, "kind")]
    parts += [f"## {t('coverage', lang)}", t("coverage_note", lang)]
    for dataset, name, titles in DATASETS:
        parts += [f"### {titles[LANGS.index(lang)]} (`{name}`)", coverage(con, lang, dataset)]
    statuses = con.execute("SELECT status, count(*) FROM meta_sheet GROUP BY 1 ORDER BY 2 DESC").fetchall()
    parts += [f"## {t('statuses', lang)}", table([t("status", lang), t("meaning", lang), t("sheets", lang)], [(f"`{s}`", STATUSES.get(s, ("", "", ""))[LANGS.index(lang)], n) for s, n in statuses])]
    unread = con.execute("SELECT f.file_id, d.url, f.error FROM meta_file f JOIN meta_document d USING (document_id) WHERE f.status = 'error' ORDER BY 1").fetchall()
    if unread:
        parts += [f"## {t('unread', lang)}", table([t("file", lang), t("reason", lang)], [(f"[{f}]({u})", (e or "")[:120]) for f, u, e in unread])]
    write_page(lang, "inventory.md", parts)


def block_datasets(con: duckdb.DuckDBPyConnection, lang: str) -> str:
    rows = []
    for _, name, titles in DATASETS:
        facts, first, last, marzes = con.execute(f"SELECT count(*), min(fiscal_year), max(fiscal_year), count(DISTINCT region_code) FROM {name} WHERE fiscal_year BETWEEN 2012 AND 2027").fetchall()[0]
        rows.append((titles[LANGS.index(lang)], f"`{name}`", facts, f"{first}–{last}", marzes))
    return table([t("dataset", lang), t("tables", lang), t("facts", lang), t("years", lang), t("marzes", lang)], rows)


def block_checks(con: duckdb.DuckDBPyConnection, lang: str) -> str:
    rows = con.execute(f"SELECT check_name, description_{lang}, checked, passed FROM qc_summary").fetchall()
    return table([t("check", lang), t("meaning", lang), t("checked", lang), t("passed", lang)], [(f"`{n}`", d, c, f"{100 * p / c:.1f} %" if c else "") for n, d, c, p in rows])


def block_counts(con: duckdb.DuckDBPyConnection, lang: str) -> str:
    links, scope, loaded, dead = con.execute("""SELECT count(*), count(*) FILTER (WHERE in_scope), count(*) FILTER (WHERE in_scope AND http_status = 200),
        count(*) FILTER (WHERE in_scope AND http_status = 404) FROM meta_document""").fetchall()[0]
    files, = con.execute("SELECT count(*) FROM meta_file").fetchall()[0]
    sheets, = con.execute("SELECT count(*) FROM meta_sheet").fetchall()[0]
    facts = sum(con.execute(f"SELECT count(*) FROM {name}").fetchall()[0][0] for _, name, _ in DATASETS)
    date, = con.execute("SELECT left(value, 10) FROM meta_build WHERE key = 'collected_at'").fetchall()[0]
    n = {k: number(v) for k, v in {"links": links, "scope": scope, "loaded": loaded, "dead": dead, "files": files, "sheets": sheets, "facts": facts}.items()}
    return {
        "en": "State of the sites on {date}: **{links}** links to documents, **{scope}** of them financial. **{loaded}** were downloaded, **{dead}** links on the sites are dead. "
              "With the contents of archives this makes **{files}** files and **{sheets}** sheets, from which **{facts}** figures were loaded.",
        "hy": "Կայքերի վիճակը {date}-ին՝ փաստաթղթերի **{links}** հղում, որոնցից **{scope}**-ը՝ ֆինանսական։ Ներբեռնվել է **{loaded}** փաստաթուղթ, կայքերի **{dead}** հղում չի աշխատում։ "
              "Արխիվների պարունակության հետ միասին սա **{files}** ֆայլ է և **{sheets}** թերթ, որոնցից բեռնվել է **{facts}** թիվ։",
        "ru": "Состояние сайтов на {date}: **{links}** ссылок на документы, из них **{scope}** финансовых. Скачано **{loaded}**, ещё **{dead}** ссылок на сайтах не работают. "
              "Вместе с содержимым архивов это **{files}** файлов и **{sheets}** листов, из которых загружено **{facts}** чисел.",
    }[lang].format(date=date, **n)


def block_coverage(con: duckdb.DuckDBPyConnection, lang: str) -> str:
    return coverage(con, lang, "community_execution")


BLOCKS = {"counts": block_counts, "datasets": block_datasets, "coverage": block_coverage, "checks": block_checks}


def fill_blocks(con: duckdb.DuckDBPyConnection) -> int:
    filled = 0
    for lang in LANGS:
        for path in [config.ROOT / README[lang], *sorted((config.DOCS_DIR / lang).glob("*.md"))]:
            if not path.exists():
                continue
            text = path.read_text(encoding="utf-8")
            new = text
            for name, block in BLOCKS.items():
                begin, end = f"<!-- begin:{name} -->", f"<!-- end:{name} -->"
                if begin in text:
                    new = new[:new.index(begin) + len(begin)] + f"\n\n{block(con, lang)}\n\n" + new[new.index(end):]
            filled += new.count("<!-- begin:")
            if new != text:
                path.write_text(new, encoding="utf-8", newline="\n")
    return filled


def run() -> None:
    con = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
    for lang in LANGS:
        dictionary(con, lang)
        inventory(con, lang)
    log.info("data dictionary and inventory in %d languages, %d blocks", len(LANGS), fill_blocks(con))
    con.close()
