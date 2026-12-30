"""Step 6: build data/arm_reg_budgets.duckdb from the parsed sheets, the decisions of the resolve step and the reference lists."""

import csv
import json
import logging
import math
import re

import duckdb
import pyarrow as pa

from . import config, people, qc
from .catalog import read_catalog
from .extract import cache_name
from .labels import canonical_map, clean_label, label_key, sentence_case
from .names import INSTITUTION_TYPES, translate_institution
from .parse import PARSED_DIR
from .parsers.grid import fold
from .resolve import RESOLVED_DIR, read_reference
from .translations import lookup, memory, needs_translation

log = logging.getLogger(__name__)

COUNT_RE = re.compile(r"թիվ|թվաքանակ|դրույք|հաստիք|քանակ|ամիս են|խմբեր|մակերես|տարածքի չափ|բնակչությ", re.IGNORECASE)
MONEY_RE = re.compile(r"դրամ|վճար|գումար|պարտք|ապառք|ֆոնդ|աշխատավարձ(?!\s*ստացող)|ծախս|եկամուտ", re.IGNORECASE)


def statements(path) -> list[str]:
    text = "\n".join(line for line in path.read_text(encoding="utf-8").splitlines() if not line.lstrip().startswith("--"))
    return [part.strip() for part in text.split(";") if part.strip()]


def load_dicts(con: duckdb.DuckDBPyConnection, table: str, rows: list[dict]) -> None:
    """Insert dictionaries by column names; empty strings become NULL."""
    columns = [(r[0], r[1]) for r in con.execute(f"SELECT column_name, data_type FROM information_schema.columns WHERE table_name = '{table}' ORDER BY ordinal_position").fetchall()]
    data = {name: pa.array([None if row.get(name) in (None, "") else str(row[name]) for row in rows], pa.string()) for name, _ in columns}
    con.register("incoming", pa.table(data))
    con.execute(f"INSERT INTO {table} SELECT {', '.join(f'CAST({name} AS {kind}) AS {name}' for name, kind in columns)} FROM incoming")
    con.unregister("incoming")


def institution_type(name: str) -> str:
    return next((en for pattern, en, _ in INSTITUTION_TYPES if re.search(pattern, name, re.IGNORECASE)), "Other")


def load_dimensions(con: duckdb.DuckDBPyConnection) -> None:
    load_dicts(con, "dim_region", [{**r, "url": f"http://{r['site']}.mtad.am/"} for r in read_reference("regions.csv")])
    communities = read_reference("communities.csv")
    load_dicts(con, "dim_community", communities)
    load_dicts(con, "dim_budget_line", read_reference("budget_lines.csv") + read_reference("extra_lines.csv"))
    for table, name in (("dim_measure", "measures"), ("dim_part", "parts"), ("dim_statement", "statements"), ("dim_document_kind", "document_kinds")):
        load_dicts(con, table, read_reference(f"{name}.csv"))
    places = {(c["region_code"], fold(c["name_hy"])): (c["name_en"], c["name_ru"]) for c in communities}
    rows = []
    for item in con.execute(f"SELECT institution_id, region_code, name_hy, institution_key FROM read_parquet('{(RESOLVED_DIR / 'institutions.parquet').as_posix()}')").fetchall():
        local = {key: names for (region, key), names in places.items() if region == item[1]}
        rows.append({
            "institution_id": item[0], "region_code": item[1], "name_hy": item[2], "institution_key": item[3], "institution_type": institution_type(item[2]),
            "name_en": translate_institution(item[2], "en", local), "name_ru": translate_institution(item[2], "ru", local),
        })
    load_dicts(con, "dim_institution", rows)


def load_metadata(con: duckdb.DuckDBPyConnection) -> None:
    documents = read_catalog("documents")
    files = read_catalog("files")["files"]
    members = read_catalog("members")["members"]
    extraction = {i["file_id"]: i for i in read_catalog("extraction")["files"]}
    path = config.CATALOG_DIR / "server_dates.json"
    dates = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    by_id = {f["document_id"]: f for f in files}
    load_dicts(con, "meta_document", [
        {**d, **{k: by_id.get(d["document_id"], {}).get(k) for k in ("format", "http_status", "bytes", "sha256")}, "page_title_hy": d["page_title"], "server_date": dates.get(d["document_id"])}
        for d in documents["documents"]
    ])
    load_dicts(con, "meta_document_link", [{**link, "document_id": d["document_id"], "page_title_hy": link["page_title"]} for d in documents["documents"] for link in d["links"]])
    rows = [{**f, "file_id": f["document_id"]} for f in files if f["http_status"] == 200] + members
    for row in rows:
        info = extraction.get(row["file_id"], {})
        row.update(status=info.get("status") or "not_read", sheet_count=info.get("sheets"), page_count=info.get("pages"), text_layer=info.get("text_layer"), error=info.get("error"))
    load_dicts(con, "meta_file", rows)
    con.execute("INSERT INTO meta_build VALUES ('collected_at', ?), ('source', 'official sites of the ten marzes on mtad.am')", [documents["collected_at"]])


# Fingerprint of a table. The hash is taken from the text of the whole row and summed: hash() of several columns ends with an XOR,
# so under bit_xor a value that stands twice in a table cancels itself and budgets of different years look equal.
FINGERPRINT = "sum(hash(row(row_no, col_no, item, line_code, article_code, measure, part, value)::VARCHAR)::HUGEINT)"


def load_sheets(con: duckdb.DuckDBPyConnection) -> None:
    con.execute(f"CREATE TEMP VIEW v AS FROM read_parquet('{(PARSED_DIR / 'values').as_posix()}/*.parquet')")
    con.execute(f"""
        INSERT INTO meta_sheet
        SELECT s.sheet_id, s.file_id, s.document_id, s.sheet_no, s.sheet_name, s.title_hy, s.form, s.classification, s.unit, r.region_code, r.fiscal_year, r.months, r.as_of_date,
               r.period_rule, r.rank, r.community_id, r.institution_id, r.statement, r.version, r.target, r.status, s.value_count, false
        FROM read_parquet('{(PARSED_DIR / 'sheets').as_posix()}/*.parquet') s JOIN read_parquet('{(RESOLVED_DIR / 'sheets.parquet').as_posix()}') r USING (sheet_id)
        ORDER BY s.sheet_id""")
    # equal tables published twice: the first copy stays
    con.execute(f"""
        CREATE TEMP TABLE prints AS SELECT sheet_id, {FINGERPRINT} AS print, count(*) AS cells FROM v
        SEMI JOIN (SELECT sheet_id FROM meta_sheet WHERE target IN ('community_budget', 'institution_budget', 'region_budget')) USING (sheet_id) GROUP BY 1""")
    con.execute("""
        CREATE TEMP TABLE copies AS SELECT sheet_id FROM (
            SELECT sheet_id, row_number() OVER (PARTITION BY target, region_code, coalesce(community_id, institution_id, 'x'), coalesce(version, 'x'), print, cells,
                                                    -- a long table with the same figures under two periods is one report: it belongs to the earlier one
                                                    CASE WHEN cells < 20 OR target = 'community_budget' THEN fiscal_year * 100 + months END
                                                    ORDER BY (period_rule = 'agreed') DESC, fiscal_year, months, sheet_id) AS n
            FROM meta_sheet JOIN prints USING (sheet_id)) WHERE n > 1""")
    con.execute("UPDATE meta_sheet SET target = NULL, status = 'duplicate' WHERE sheet_id IN (FROM copies)")
    con.execute("""
        INSERT INTO meta_column
        SELECT sheet_id, col_no, any_value(column_label), any_value(line_code), any_value(part), any_value(measure), any_value(column_year)
        FROM v SEMI JOIN (SELECT sheet_id FROM meta_sheet WHERE target IN ('community_execution', 'community_indicator')) USING (sheet_id) GROUP BY 1, 2 ORDER BY 1, 2""")


def load_labels(con: duckdb.DuckDBPyConnection) -> dict[str, list[str]]:
    """dim_indicator and dim_item with translations; returns the labels in order of frequency."""
    records = memory()
    known = {key: row["hy"] for key, row in records.items() if row["reviewed"] == "true" and " > " not in row["hy"]}
    out = {}
    for table, condition in (
        ("indicator", "target IN ('community_execution', 'community_indicator') AND v.line_code IS NULL"),
        ("item", "target IN ('institution_budget', 'region_budget')"),
    ):
        raw = con.execute(f"SELECT item, count(*) FROM v JOIN meta_sheet s USING (sheet_id) WHERE {condition} AND item IS NOT NULL AND value <> 0 GROUP BY 1").fetchall()
        clean: dict[str, str] = {}
        counts: dict[str, int] = {}
        for item, count in raw:
            parts = [sentence_case(clean_label(part, dates=True)) for part in item.split(" > ")]
            clean[item] = " > ".join(p for p in parts if len(p) > 1) or item
            for part in clean[item].split(" > "):
                counts[part] = counts.get(part, 0) + count
        spelling = canonical_map(counts, known)
        final = {item: " > ".join(dict.fromkeys(spelling[p] for p in text.split(" > "))) for item, text in clean.items()}
        weight: dict[str, int] = {}
        for item, count in raw:
            weight[final[item]] = weight.get(final[item], 0) + count
        order = sorted(weight, key=lambda t: (-weight[t], t))
        ids = {text: number for number, text in enumerate(order, 1)}
        rows = []
        for text in order:
            (en, method), (ru, _) = lookup(records, text, "en"), lookup(records, text, "ru")
            if not needs_translation(text):
                en, ru, method = text, text, "copied"
            leaf = text.split(" > ")[-1]
            rows.append({
                f"{table}_id": ids[text], "name_hy": text, "name_en": en, "name_ru": ru, "translation_method": method,
                "unit": "count" if COUNT_RE.search(leaf) and not MONEY_RE.search(leaf) else "thousand_amd",
            })
        load_dicts(con, f"dim_{table}", rows)
        con.register("label_rows", pa.table({"item": list(final), "label_id": pa.array([ids[t] for t in final.values()], pa.int32())}))
        con.execute(f"CREATE TEMP TABLE {table}_map AS FROM label_rows")
        con.unregister("label_rows")
        out[table] = order
    return out


def closest_year(total: float | None, plans: dict[int, float], years: list[int]) -> int:
    """Year of a budget posted under several years: the one whose plan in the reports is closest to the total, else the first."""
    known = {year: abs(math.log(total / plans[year])) for year in years if total and plans.get(year)}
    return min(known, key=lambda year: (round(known[year], 3), year)) if len(known) == len(years) else years[0]


def settle_budget_copies(con: duckdb.DuckDBPyConnection) -> None:
    """The same budget is often posted again a year later, whole or in parts. It stays only in the year it belongs to."""
    groups = con.execute("""
        SELECT s.community_id, list(DISTINCT s.fiscal_year ORDER BY s.fiscal_year) AS years, list(s.sheet_id ORDER BY s.sheet_id) AS sheets, list(s.fiscal_year ORDER BY s.sheet_id) AS sheet_years, any_value(t.total) AS total
        FROM meta_sheet s JOIN prints USING (sheet_id)
        LEFT JOIN (SELECT sheet_id, max(value) AS total FROM v WHERE line_code = '1000' AND part = 'total' AND measure = 'plan_annual' AND value > 0 GROUP BY 1) t USING (sheet_id)
        WHERE s.target = 'community_budget' AND cells >= 20 AND s.fiscal_year IS NOT NULL
        GROUP BY s.community_id, s.version, s.classification, print, cells HAVING count(DISTINCT s.fiscal_year) > 1
        ORDER BY total NULLS FIRST, min(s.sheet_id)""").fetchall()
    plans: dict[str, dict[int, float]] = {}
    for community, year, value in con.execute("""
            SELECT community_id, fiscal_year, arg_min(value, months) FROM fact_community_execution
            WHERE line_code = '1000' AND part = 'total' AND measure = 'plan_annual' AND value > 0 GROUP BY 1, 2""").fetchall():
        plans.setdefault(community, {})[year] = value
    # the sheet of revenue decides for the other sheets of the same budget, the largest total if there are several
    chosen = {(community, tuple(years)): closest_year(total / 1000 if total > 30e6 else total, plans.get(community, {}), years) for community, years, _, _, total in groups if total}
    copies = [sheet for community, years, sheets, sheet_years, _ in groups for sheet, year in zip(sheets, sheet_years, strict=True) if year != chosen.get((community, tuple(years)), years[0])]
    con.execute("UPDATE meta_sheet SET target = NULL, status = 'duplicate' WHERE sheet_id IN (SELECT unnest(?))", [copies])
    log.info("%d sheets repeat the budget of another year", len(copies))


def load_facts(con: duckdb.DuckDBPyConnection) -> None:
    for name in ("entity_map", "institution_map", "homonyms"):
        con.execute(f"CREATE TEMP TABLE {name} AS FROM read_parquet('{(RESOLVED_DIR / f'{name}.parquet').as_posix()}')")
    # Several sheets can report one figure: the best source wins, zeros take part in the choice and are dropped after it.
    con.execute("""
        CREATE TEMP TABLE matrix AS
        SELECT s.region_code, coalesce(h.community_id, m.community_id) AS community_id, v.is_total, v.entity, s.fiscal_year, s.months, s.as_of_date, v.line_code, i.label_id AS indicator_id,
               v.column_year, v.part, v.measure, v.value, v.sheet_id, v.row_no, v.col_no,
               s.source_rank * 2 + (s.target = 'community_execution')::INT AS weight, n.filled
        FROM v JOIN meta_sheet s USING (sheet_id)
        JOIN (SELECT sheet_id, count(*) FILTER (WHERE value <> 0) AS filled FROM v GROUP BY 1) n USING (sheet_id)
        LEFT JOIN homonyms h ON h.sheet_id = v.sheet_id AND h.row_no = v.row_no
        LEFT JOIN entity_map m ON m.entity = v.entity AND m.region_code = s.region_code
        LEFT JOIN indicator_map i ON i.item = v.item AND v.line_code IS NULL
        WHERE s.target IN ('community_execution', 'community_indicator')""")
    other_year = "(line_code IS NOT NULL AND measure NOT IN ('balance_start', 'balance_end', 'debt_start', 'debt_end') AND column_year IS NOT NULL AND column_year <> fiscal_year AND NOT (column_year = fiscal_year + 1 AND months = 12))"
    con.execute(f"DELETE FROM matrix WHERE {other_year}")
    # a helper column with one number in all rows is not a figure of the communities
    con.execute("""
        CREATE TEMP TABLE constant_columns AS SELECT sheet_id, col_no FROM matrix WHERE NOT is_total AND value <> 0
        GROUP BY 1, 2 HAVING count(DISTINCT row_no) >= 20 AND count(DISTINCT value) = 1 AND any_value(value) > 100""")
    con.execute("DELETE FROM matrix WHERE (sheet_id, col_no) IN (SELECT (sheet_id, col_no) FROM constant_columns)")
    con.execute("""
        INSERT INTO fact_community_execution
        SELECT region_code, community_id, fiscal_year, months, as_of_date, line_code, part, measure, value, sheet_id, row_no, col_no FROM (
            SELECT *, row_number() OVER (PARTITION BY community_id, fiscal_year, months, line_code, part, measure ORDER BY weight DESC, filled DESC, sheet_id DESC, (value <> 0) DESC, row_no, col_no) AS n
            FROM matrix WHERE line_code IS NOT NULL AND NOT is_total AND community_id IS NOT NULL)
        WHERE n = 1 AND value <> 0 ORDER BY region_code, fiscal_year, months, community_id, line_code, part, measure""")
    con.execute("""
        INSERT INTO fact_region_execution
        SELECT region_code, fiscal_year, months, as_of_date, line_code, part, measure, value, sheet_id, row_no, col_no FROM (
            SELECT *, row_number() OVER (PARTITION BY region_code, fiscal_year, months, line_code, part, measure ORDER BY weight DESC, filled DESC, sheet_id DESC, abs(value) DESC, row_no DESC, col_no) AS n
            FROM matrix WHERE line_code IS NOT NULL AND is_total)
        WHERE n = 1 AND value <> 0 ORDER BY region_code, fiscal_year, months, line_code, part, measure""")
    con.execute("""
        INSERT INTO fact_community_indicator
        SELECT region_code, community_id, fiscal_year, months, as_of_date, indicator_id, column_year, part, measure, value, sheet_id, row_no, col_no FROM (
            SELECT *, row_number() OVER (PARTITION BY community_id, fiscal_year, months, indicator_id, column_year, part, measure ORDER BY weight DESC, filled DESC, sheet_id DESC, (value <> 0) DESC, row_no, col_no) AS n
            FROM matrix WHERE indicator_id IS NOT NULL AND NOT is_total AND community_id IS NOT NULL)
        WHERE n = 1 AND value <> 0 ORDER BY region_code, fiscal_year, months, community_id, indicator_id""")
    settle_budget_copies(con)
    con.execute("""
        INSERT INTO fact_community_budget
        SELECT region_code, community_id, fiscal_year, months, version, line_code, article_code, part, measure, value, sheet_id, row_no, col_no FROM (
            SELECT s.region_code, s.community_id, s.fiscal_year, s.months, s.version, v.line_code, v.article_code, v.part, v.measure, v.value, v.sheet_id, v.row_no, v.col_no,
                   row_number() OVER (PARTITION BY s.community_id, s.fiscal_year, s.months, s.version, v.line_code, v.article_code, v.part, v.measure ORDER BY n.filled DESC, v.sheet_id, (v.value <> 0) DESC, v.row_no, v.col_no) AS n
            FROM v JOIN meta_sheet s USING (sheet_id) JOIN (SELECT sheet_id, count(*) FILTER (WHERE value <> 0) AS filled FROM v GROUP BY 1) n USING (sheet_id)
            WHERE s.target = 'community_budget' AND v.line_code IS NOT NULL AND (v.column_year IS NULL OR v.column_year = s.fiscal_year))
        WHERE n = 1 AND value <> 0 ORDER BY region_code, community_id, fiscal_year, version, line_code, article_code, part, measure""")
    con.execute("""
        INSERT INTO fact_institution_budget
        SELECT s.region_code, coalesce(s.institution_id, m.institution_id), s.fiscal_year, s.months, s.statement, i.label_id, v.article_code, v.item_no, v.measure, v.value, s.unit, v.sheet_id, v.row_no, v.col_no
        FROM v JOIN meta_sheet s USING (sheet_id) LEFT JOIN institution_map m ON m.sheet_id = v.sheet_id AND m.entity = v.entity LEFT JOIN item_map i ON i.item = v.item
        WHERE s.target = 'institution_budget' AND v.value <> 0 AND (s.form = 'item_table' OR m.institution_id IS NOT NULL)
        ORDER BY s.region_code, 2, s.fiscal_year, s.months, v.sheet_id, v.row_no, v.col_no""")
    con.execute("""
        INSERT INTO fact_region_budget
        SELECT s.region_code, d.kind, s.fiscal_year, s.months, i.label_id, v.article_code, v.program_code, v.item_no, v.measure, v.column_year, v.column_label, v.value,
               -- a table of property has quantities, years and prices side by side: the heading of the column decides
               CASE WHEN regexp_matches(lower(v.column_label), 'տարեթիվ') THEN 'year'
                    WHEN regexp_matches(lower(v.column_label), 'հազ[. ]*դրամ') THEN 'thousand_amd'
                    WHEN regexp_matches(lower(v.column_label), 'դոլար') THEN 'usd'
                    WHEN regexp_matches(lower(v.column_label), 'քանակ|թիվը?\\s*$|տևողությ') THEN 'count'
                    WHEN regexp_matches(lower(v.column_label), '%|տոկոս') THEN 'percent'
                    WHEN regexp_matches(lower(v.column_label), '[(/]\\s*դրամ\\s*[)/]') THEN 'amd'
                    ELSE s.unit END, v.sheet_id, v.row_no, v.col_no
        FROM v JOIN meta_sheet s USING (sheet_id) JOIN meta_document d USING (document_id) LEFT JOIN item_map i ON i.item = v.item
        WHERE s.target = 'region_budget' AND v.value <> 0 ORDER BY s.region_code, s.fiscal_year, v.sheet_id, v.row_no, v.col_no""")
    con.execute("CREATE TEMP TABLE unmatched AS SELECT region_code, entity, min(sheet_id) AS sheet_id, count(DISTINCT sheet_id) AS sheets FROM matrix WHERE community_id IS NULL AND NOT is_total AND entity IS NOT NULL AND value <> 0 GROUP BY 1, 2")
    con.execute("DROP TABLE matrix")


def longest_rising(values: list[float], tolerance: float = 0.97) -> set[int]:
    """Positions of the longest sequence that does not fall (small corrections are allowed)."""
    best: list[tuple[int, int | None]] = []
    for i, value in enumerate(values):
        before = [(best[j][0], j) for j in range(i) if value >= tolerance * values[j]]
        length, j = max(before, default=(0, None))
        best.append((length + 1, j))
    position: int | None = max(range(len(best)), key=lambda i: best[i][0]) if best else None
    keep = set()
    while position is not None:
        keep.add(position)
        position = best[position][1]
    return keep


def drop_double_breakdowns(con: duckdb.DuckDBPyConnection) -> None:
    """After a merger some reports split the same money twice: by the new communities and by the former ones. The former ones go to raw_cell."""
    sheets = [row[0] for row in con.execute("""
        WITH p AS (SELECT region_code, fiscal_year, months, sheet_id, left(line_code, 1) AS form, list(DISTINCT community_id) AS ids
                   FROM fact_community_execution WHERE line_code IN ('1000', '4000', '2100') AND measure = 'plan_annual' GROUP BY ALL)
        SELECT DISTINCT a.sheet_id FROM p a JOIN p b ON a.region_code = b.region_code AND a.fiscal_year = b.fiscal_year AND a.months = b.months AND a.form = b.form
        WHERE len(a.ids) > len(b.ids) AND len(b.ids) >= 3 AND len(list_intersect(a.ids, b.ids)) = 0""").fetchall()]
    for table in ("fact_community_execution", "fact_region_execution"):
        con.execute(f"DELETE FROM {table} WHERE sheet_id IN (SELECT unnest(?))", [sheets])
    con.execute("UPDATE meta_sheet SET target = 'raw_cell', status = 'double_breakdown' WHERE sheet_id IN (SELECT unnest(?))", [sheets])
    log.info("%d sheets repeat the figures by former communities", len(sheets))


def mark_contradictions(con: duckdb.DuckDBPyConnection) -> None:
    """Reports are cumulative, so the total of the marz cannot fall: a report that breaks the row of the others is marked."""
    rows = con.execute("""
        SELECT region_code, fiscal_year, l.classification, months, sum(value) AS total, list(DISTINCT sheet_id) AS sheets
        FROM fact_community_execution JOIN dim_budget_line l USING (line_code)
        WHERE measure = 'actual' AND (line_code = '1000' AND part = 'total' OR line_code = '4000' AND part = 'admin' OR l.classification = 'functional' AND l.level = 1 AND part = 'admin')
        GROUP BY ALL ORDER BY ALL""").fetchall()
    groups: dict[tuple, list] = {}
    for region, year, classification, _, total, sheets in rows:
        groups.setdefault((region, year, classification), []).append((total, sheets))
    bad = {sheet for group in groups.values() for i, (_, sheets) in enumerate(group) if i not in longest_rising([g[0] for g in group]) for sheet in sheets}
    con.execute("UPDATE meta_sheet SET suspicious = true WHERE sheet_id IN (SELECT unnest(?))", [sorted(bad)])
    # two tables of the same schools for one period: the one with less than a half of the money is a report for a shorter period
    con.execute("""
        UPDATE meta_sheet SET suspicious = true WHERE sheet_id IN (
            WITH t AS (SELECT region_code, fiscal_year, months, statement, sheet_id, count(DISTINCT institution_id) AS n, sum(value) AS total FROM fact_institution_budget
                       WHERE measure = 'cash' GROUP BY ALL HAVING n >= 20)
            SELECT a.sheet_id FROM t a JOIN t b USING (region_code, fiscal_year, months, statement) WHERE a.n BETWEEN 0.8 * b.n AND 1.25 * b.n AND a.total < 0.5 * b.total)""")
    log.info("%d reports contradict the other reports of the year", len(bad))


def rescale_budgets(con: duckdb.DuckDBPyConnection) -> None:
    """Some communities fill the form «in thousand drams» in drams: such files are found by size and divided by 1000."""
    con.execute("""
        CREATE TEMP TABLE scaled AS
        WITH size AS (SELECT file_id, any_value(b.community_id) AS community_id, any_value(b.fiscal_year) AS fiscal_year, max(value) AS total
                      FROM fact_community_budget b JOIN meta_sheet USING (sheet_id) WHERE line_code IN ('1000', '2000', '4000') GROUP BY 1),
             report AS (SELECT community_id, fiscal_year, max(value) AS total FROM fact_community_execution WHERE line_code = '1000' AND part = 'total' AND measure = 'plan_annual' GROUP BY 1, 2),
             usual AS (SELECT community_id, median(total) AS total FROM report GROUP BY 1)
        SELECT file_id FROM size LEFT JOIN report r USING (community_id, fiscal_year) LEFT JOIN usual u USING (community_id)
        WHERE size.total / coalesce(r.total, u.total) BETWEEN 200 AND 5000 OR size.total > 30e6""")
    con.execute("UPDATE meta_sheet SET unit = 'amd' WHERE target = 'community_budget' AND file_id IN (FROM scaled)")
    con.execute("UPDATE fact_community_budget SET value = value / 1000 WHERE sheet_id IN (SELECT sheet_id FROM meta_sheet WHERE target = 'community_budget' AND file_id IN (FROM scaled))")
    log.info("%d budget files in drams are converted to thousand drams", con.execute("SELECT count(*) FROM scaled").fetchall()[0][0])


def load_raw_cells(con: duckdb.DuckDBPyConnection) -> None:
    files = [row[0] for row in con.execute("SELECT DISTINCT file_id FROM meta_sheet WHERE target = 'raw_cell'").fetchall()]
    paths = {(config.CELLS_DIR / f"{cache_name(f)}.parquet").as_posix(): f for f in files}
    names = list(paths)
    con.register("paths", pa.table({"path": names, "file_id": [paths[n] for n in names]}))
    for start in range(0, len(names), 400):
        con.execute("""
            INSERT INTO raw_cell
            SELECT p.file_id || '#' || c.sheet_no, c.row_no, c.col_no, CASE WHEN c.value_num IS NULL THEN c.value_text END, c.value_num
            FROM read_parquet(?, filename = 'path') c JOIN paths p ON p.path = replace(c.path, '\\', '/')
            SEMI JOIN (SELECT sheet_id FROM meta_sheet WHERE target = 'raw_cell') s ON s.sheet_id = p.file_id || '#' || c.sheet_no
            WHERE c.value_num IS NOT NULL OR trim(c.value_text) <> ''""", [names[start:start + 400]])
    texts = [row[0] for row in con.execute("SELECT DISTINCT text_hy FROM raw_cell WHERE regexp_matches(lower(text_hy), 'յան|ենց|ունց')").fetchall()]
    masked = {text: people.mask(text) for text in texts if people.names_in(text)}
    con.register("masked", pa.table({"old": pa.array(list(masked), pa.string()), "new": pa.array(list(masked.values()), pa.string())}))
    con.execute("UPDATE raw_cell SET text_hy = masked.new FROM masked WHERE raw_cell.text_hy = masked.old")
    log.info("%d texts with names of people are masked", len(masked))


def label_documents(con: duckdb.DuckDBPyConnection) -> None:
    """Descriptions of documents in English and Russian from what is known about them."""
    for lang, months, whole in (("en", "' (' || months || ' months)'", "''"), ("ru", "' (' || months || ' мес.)'", "' г.'")):
        con.execute(f"""
            UPDATE meta_document SET label_{lang} = x.label FROM (
                SELECT d.document_id, k.name_{lang} || ' — ' || r.name_{lang} || coalesce(', ' || c.name_{lang}, ', ' || i.name_{lang}, '') || coalesce(', ' || p.fiscal_year || CASE WHEN months < 12 THEN {months} ELSE {whole} END, '') AS label
                FROM meta_document d JOIN dim_document_kind k USING (kind) JOIN dim_region r USING (region_code)
                LEFT JOIN (SELECT document_id, mode(fiscal_year ORDER BY fiscal_year) AS fiscal_year, mode(months ORDER BY months) AS months, CASE WHEN count(DISTINCT community_id) = 1 THEN any_value(community_id) END AS community_id,
                                  CASE WHEN count(DISTINCT institution_id) = 1 THEN any_value(institution_id) END AS institution_id
                           FROM meta_sheet WHERE target IS NOT NULL AND source_rank > 0 GROUP BY 1) p USING (document_id)
                LEFT JOIN dim_community c USING (community_id) LEFT JOIN dim_institution i USING (institution_id)) x
            WHERE x.document_id = meta_document.document_id""")


def write_pending(labels: dict[str, list[str]]) -> int:
    """List of labels without a translation, the input of the `translate` step."""
    records = memory()
    missing = [t for t in dict.fromkeys(part for label in labels["indicator"] + labels["item"] for part in label.split(" > ")) if needs_translation(t) and not (lookup(records, t, "en")[0] and lookup(records, t, "ru")[0])]
    path = config.INTERIM_DIR / "untranslated.csv"
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["hy"])
        writer.writerows([t] for t in missing)
    return len(missing)


def comment_all(con: duckdb.DuckDBPyConnection) -> None:
    """COMMENT ON for tables, views and columns from data/reference/descriptions.csv (the English text)."""
    texts = {(row["object"], row["column"]): row["en"].replace("'", "''") for row in read_reference("descriptions.csv")}
    for name, kind in con.execute("SELECT table_name, table_type FROM information_schema.tables WHERE table_schema = 'main' AND table_catalog = current_database()").fetchall():
        if text := texts.get((name, "")):
            con.execute(f"COMMENT ON {'VIEW' if kind == 'VIEW' else 'TABLE'} {name} IS '{text}'")
        if kind == "VIEW":
            continue
        for (column,) in con.execute("SELECT column_name FROM information_schema.columns WHERE table_name = ? AND table_catalog = current_database()", [name]).fetchall():
            if text := texts.get((name, column)) or texts.get(("*", column)):
                con.execute(f'COMMENT ON COLUMN {name}."{column}" IS \'{text}\'')


def run() -> None:
    target = config.DUCKDB_PATH.with_suffix(".tmp")
    for path in (target, target.with_suffix(".tmp.wal")):
        path.unlink(missing_ok=True)
    con = duckdb.connect(str(target))
    con.execute("SET preserve_insertion_order = true")
    con.execute("SET enable_progress_bar = false")
    for sql in statements(config.SQL_DIR / "schema.sql"):
        con.execute(sql)
    for step in (load_dimensions, load_metadata, load_sheets):
        step(con)
        log.info("%s done", step.__name__)
    labels = load_labels(con)
    log.info("%d indicators, %d items, %d labels without translation", len(labels["indicator"]), len(labels["item"]), write_pending(labels))
    for step in (load_facts, drop_double_breakdowns, mark_contradictions, rescale_budgets, load_raw_cells, label_documents):
        step(con)
        log.info("%s done", step.__name__)
    for sql in statements(config.SQL_DIR / "views.sql"):
        con.execute(sql)
    qc.run(con)
    for (table,) in con.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'main' AND table_type = 'BASE TABLE' AND table_catalog = current_database() ORDER BY 1").fetchall():
        log.info("%-28s %10d", table, con.execute(f"SELECT count(*) FROM {table}").fetchone()[0])
    comment_all(con)
    con.execute("CHECKPOINT")
    con.close()
    target.replace(config.DUCKDB_PATH)
    log.info("%s: %.0f MB", config.DUCKDB_PATH.name, config.DUCKDB_PATH.stat().st_size / 1e6)


__all__ = ["label_key", "run", "statements"]
