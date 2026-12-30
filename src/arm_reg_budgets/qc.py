"""Automatic checks of the built database: qc_issue (every finding) and qc_summary (totals). Nothing is corrected here."""

import logging

import duckdb

from . import config

log = logging.getLogger(__name__)

# (name, severity, SQL with region_code, sheet_id, subject, expected, found, ok; descriptions hy, en, ru)
CHECKS = (
    ("parts_sum", "warning", """
        WITH p AS (SELECT region_code, community_id, fiscal_year, months, measure, min(sheet_id) AS sheet_id,
                          sum(value) FILTER (WHERE part = 'total' AND line_code = '1000') AS total, sum(value) FILTER (WHERE part = 'admin' AND line_code = '1000') AS admin,
                          sum(value) FILTER (WHERE part = 'fund' AND line_code = '1000') AS fund, max(value) FILTER (WHERE line_code = '1392') AS transfer
                   FROM fact_community_execution WHERE measure IN ('plan_annual', 'plan_period', 'actual') GROUP BY ALL)
        SELECT region_code, sheet_id, concat_ws(' ', community_id, fiscal_year, months, measure) AS subject, coalesce(admin, 0) + fund - coalesce(transfer, 0) AS expected, total AS found,
               abs(total - expected) <= 1 + 0.001 * abs(total) OR abs(total - coalesce(admin, 0) - fund) <= 1 + 0.001 * abs(total) AS ok
        FROM p WHERE total IS NOT NULL AND fund IS NOT NULL""",
     "Եկամուտներ՝ ընդամենը = վարչական + ֆոնդային − տող 1392 (փոխանցում վարչական բյուջեից ֆոնդային)",
     "Revenue: total = administrative + fund - line 1392 (transfer from the administrative to the fund budget)",
     "Доходы: всего = административная + фондовая − строка 1392 (перечисление из административного бюджета в фондовый)"),
    ("region_total", "warning", """
        WITH s AS (SELECT region_code, fiscal_year, months, line_code, part, measure, sum(value) AS total FROM fact_community_execution GROUP BY ALL)
        SELECT t.region_code, t.sheet_id, concat_ws(' ', t.fiscal_year, t.months, t.line_code, t.part, t.measure) AS subject, t.value AS expected, s.total AS found,
               abs(s.total - t.value) <= 1 + 0.005 * abs(t.value) AS ok
        FROM fact_region_execution t JOIN s USING (region_code, fiscal_year, months, line_code, part, measure)""",
     "Համայնքների գումարը = աղյուսակի «Ընդամենը» տողը", "Sum of the communities = the total row of the table", "Сумма по общинам = строка «Всего» в таблице"),
    ("revenue_children", "info", """
        WITH p AS (SELECT region_code, community_id, fiscal_year, version, part, measure, min(sheet_id) AS sheet_id,
                          sum(value) FILTER (WHERE line_code = '1000') AS total,
                          sum(value) FILTER (WHERE line_code IN ('1100', '1200', '1300')) AS children, count(*) FILTER (WHERE line_code IN ('1100', '1200', '1300')) AS n
                   FROM fact_community_budget WHERE measure = 'plan_annual' AND part = 'admin' GROUP BY ALL)
        SELECT region_code, sheet_id, concat_ws(' ', community_id, fiscal_year, version, part) AS subject, total AS expected, children AS found,
               abs(total - children) <= 1 + 0.001 * abs(total) AS ok FROM p WHERE total IS NOT NULL AND n = 3""",
     "Համայնքի բյուջե, վարչական մաս՝ ընդամենը եկամուտներ (1000) = 1100 + 1200 + 1300", "Community budget, administrative part: total revenue (1000) = 1100 + 1200 + 1300", "Бюджет общины, административная часть: всего доходов (1000) = 1100 + 1200 + 1300"),
    ("expenditure_parts", "warning", """
        WITH p AS (SELECT region_code, community_id, fiscal_year, months, measure, min(sheet_id) AS sheet_id, max(value) FILTER (WHERE line_code = '4000' AND part = 'total') AS total,
                          max(value) FILTER (WHERE line_code = '4000' AND part = 'admin') + max(value) FILTER (WHERE line_code = '4000' AND part = 'fund') AS parts,
                          coalesce(max(value) FILTER (WHERE line_code = '1392'), 0) AS inner_transfer
                   FROM fact_community_execution WHERE measure IN ('actual', 'plan_annual') GROUP BY ALL)
        SELECT region_code, sheet_id, concat_ws(' ', community_id, fiscal_year, months, measure) AS subject, total AS expected, parts - inner_transfer AS found,
               least(abs(total - parts), abs(total - parts + inner_transfer)) <= 1 + 0.001 * abs(total) AS ok FROM p WHERE total IS NOT NULL AND parts IS NOT NULL""",
     "Ծախսեր (4000)՝ ընդամենը = վարչական + ֆոնդային − տող 1392", "Expenditure (4000): total = administrative + fund − line 1392", "Расходы (4000): всего = административная + фондовая − строка 1392"),
    ("report_sequence", "warning", """
        SELECT region_code, sheet_id, concat_ws(' ', region_code, fiscal_year, months, classification) AS subject, NULL::DOUBLE AS expected, NULL::DOUBLE AS found, NOT suspicious AS ok
        FROM meta_sheet WHERE target = 'community_execution'""",
     "Հաշվետվությունը չի հակասում տարվա մյուս հաշվետվություններին (մարզի ընդամենը չի նվազում)", "The report does not contradict the other reports of the year (the total of the marz does not fall)",
     "Отчёт не противоречит другим отчётам года (итог марза не убывает)"),
    ("cumulative_growth", "warning", """
        SELECT region_code, sheet_id, concat_ws(' ', community_id, fiscal_year, months) AS subject, before AS expected, value AS found, value >= 0.98 * before - 10 AS ok FROM (
            SELECT *, lag(value) OVER (PARTITION BY community_id, fiscal_year ORDER BY months) AS before FROM fact_community_execution
            WHERE line_code = '1000' AND part = 'total' AND measure = 'actual') WHERE before IS NOT NULL""",
     "Փաստացի եկամուտները տարվա ընթացքում չեն նվազում (հաշվետվություններն աճողական են)", "Actual revenue does not fall during the year (reports are cumulative)", "Фактические доходы не убывают в течение года (отчёты нарастающим итогом)"),
    ("scale_jump", "warning", """
        SELECT region_code, sheet_id, concat_ws(' ', community_id, fiscal_year) AS subject, before AS expected, value AS found, value BETWEEN before / 20 AND before * 20 AS ok FROM (
            SELECT *, lag(value) OVER (PARTITION BY community_id ORDER BY fiscal_year) AS before FROM (
                SELECT region_code, community_id, fiscal_year, arg_max(value, months) AS value, arg_max(sheet_id, months) AS sheet_id FROM fact_community_execution
                WHERE line_code = '1000' AND part = 'total' AND measure = 'plan_annual' GROUP BY 1, 2, 3)) WHERE before > 0""",
     "Տարեկան պլանը նախորդ տարվա համեմատ 20 անգամից ավելի չի փոխվում (չափի միավորի սխալ կամ համայնքների միավորում)",
     "The annual plan changes less than 20 times against the previous year (unit error or merger of communities)",
     "Годовой план меняется менее чем в 20 раз к прошлому году (ошибка единицы измерения или объединение общин)"),
    ("budget_balance", "info", """
        WITH p AS (SELECT region_code, community_id, fiscal_year, version, min(sheet_id) AS sheet_id, max(value) FILTER (WHERE line_code = '1000') AS revenue,
                          max(value) FILTER (WHERE line_code = '4000') AS expenditure, max(value) FILTER (WHERE line_code = '2000') AS functional
                   FROM fact_community_budget WHERE part = 'total' AND measure = 'plan_annual' AND article_code IS NULL GROUP BY ALL)
        SELECT region_code, sheet_id, concat_ws(' ', community_id, fiscal_year, version) AS subject, expenditure AS expected, functional AS found, abs(expenditure - functional) <= 1 + 0.001 * expenditure AS ok
        FROM p WHERE expenditure IS NOT NULL AND functional IS NOT NULL""",
     "Համայնքի բյուջե՝ ծախսերը գործառական և տնտեսագիտական դասակարգմամբ հավասար են", "Community budget: functional and economic expenditure are equal", "Бюджет общины: расходы по функциональной и экономической классификации равны"),
    ("budget_vs_report", "info", """
        WITH b AS (SELECT region_code, community_id, fiscal_year, max(value) AS plan, min(sheet_id) AS sheet_id FROM fact_community_budget
                   WHERE line_code = '1000' AND part = 'total' AND measure = 'plan_annual' AND version = 'initial' GROUP BY ALL),
             r AS (SELECT community_id, fiscal_year, arg_min(value, months) AS plan FROM fact_community_execution WHERE line_code = '1000' AND part = 'total' AND measure = 'plan_annual' GROUP BY ALL)
        SELECT region_code, b.sheet_id, concat_ws(' ', community_id, fiscal_year) AS subject, b.plan AS expected, r.plan AS found, r.plan BETWEEN 0.5 * b.plan AND 2 * b.plan AS ok
        FROM b JOIN r USING (community_id, fiscal_year)""",
     "Համայնքի հաստատված բյուջեն մոտ է մարզի հաշվետվության տարեկան պլանին", "The approved community budget is close to the annual plan in the report of the marz", "Утверждённый бюджет общины близок к годовому плану в отчёте марза"),
    ("unmatched_name", "info", """
        SELECT region_code, sheet_id, entity AS subject, NULL::DOUBLE AS expected, sheets::DOUBLE AS found, false AS ok FROM unmatched
        UNION ALL SELECT region_code, NULL, community_id, NULL, NULL, true FROM dim_community WHERE community_id IN (SELECT community_id FROM fact_community_execution)""",
     "Համայնքի անվանումը գտնված է տեղեկատուում", "The name of the community is found in the reference list", "Название общины найдено в справочнике"),
    ("dead_link", "info", """
        SELECT region_code, NULL AS sheet_id, url AS subject, 200::DOUBLE AS expected, http_status::DOUBLE AS found, coalesce(http_status, 0) = 200 AS ok FROM meta_document WHERE in_scope""",
     "Կայքի հղումը գործում է", "The link on the site works", "Ссылка на сайте работает"),
    ("unread_file", "info", """
        SELECT d.region_code, NULL AS sheet_id, f.file_id || ' ' || coalesce(f.error, f.status) AS subject, NULL::DOUBLE AS expected, NULL::DOUBLE AS found, f.status IN ('ok', 'archive') AS ok
        FROM meta_file f JOIN meta_document d USING (document_id)""",
     "Ֆայլը կարդացվել է", "The file was read", "Файл прочитан"),
    ("scanned_pdf", "info", """
        SELECT d.region_code, NULL AS sheet_id, f.file_id AS subject, NULL::DOUBLE AS expected, f.page_count::DOUBLE AS found, f.text_layer = 'armenian' AS ok
        FROM meta_file f JOIN meta_document d USING (document_id) WHERE f.page_count IS NOT NULL""",
     "PDF ֆայլն ունի ընթեռնելի տեքստային շերտ (սկանները չեն ճանաչվում)", "The PDF has a readable text layer (scans are not recognised)", "PDF имеет читаемый текстовый слой (сканы не распознаются)"),
    ("translated_value", "info", """
        SELECT region_code, NULL AS sheet_id, name_hy AS subject, NULL::DOUBLE AS expected, count(*)::DOUBLE AS found, name_en IS NOT NULL AND name_ru IS NOT NULL AS ok FROM (
            SELECT region_code, name_hy, name_en, name_ru FROM fact_community_indicator JOIN dim_indicator USING (indicator_id)
            UNION ALL SELECT region_code, name_hy, name_en, name_ru FROM fact_institution_budget JOIN dim_item USING (item_id)
            UNION ALL SELECT region_code, name_hy, name_en, name_ru FROM fact_region_budget JOIN dim_item USING (item_id)) GROUP BY ALL""",
     "Տողի անվանումը թարգմանված է անգլերեն և ռուսերեն (հաշվվում են տարբեր անվանումները)", "The name of the line is translated into English and Russian (distinct names are counted)", "Название строки переведено на английский и русский (считаются разные названия)"),
)


def run(con: duckdb.DuckDBPyConnection) -> None:
    for name, severity, sql, *descriptions in CHECKS:
        con.execute(f"CREATE OR REPLACE TEMP TABLE result AS {sql}")
        con.execute("INSERT INTO qc_issue SELECT ?, ?, region_code, sheet_id, subject, expected, found FROM result WHERE NOT ok ORDER BY ALL", [name, severity])
        con.execute("INSERT INTO qc_summary SELECT ?, count(*), count(*) FILTER (WHERE ok), ?, ?, ? FROM result", [name, *descriptions])
        if name == "translated_value":
            # most names without a translation are rare: the same check, counted in figures
            con.execute("INSERT INTO qc_summary SELECT 'translated_figure', sum(found), coalesce(sum(found) FILTER (WHERE ok), 0), ?, ?, ? FROM result HAVING count(*) > 0", [
                "Թվի տողի անվանումը թարգմանված է (հաշվվում են թվերը)", "The figure has a translated name of the line (figures are counted)", "У числа переведено название строки (считаются числа)",
            ])
    for name, checked, passed in con.execute("SELECT check_name, checked, passed FROM qc_summary").fetchall():
        log.info("%-20s %8d checked, %6.1f %% passed", name, checked, 100 * passed / checked if checked else 0)


def report() -> None:
    """`make qc`: the totals of the last build."""
    con = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
    for name, checked, passed, text in con.execute("SELECT check_name, checked, passed, description_en FROM qc_summary").fetchall():
        print(f"{name:<20} {passed:>9} of {checked:>9}  {100 * passed / checked if checked else 0:6.1f} %  {text}")
    con.close()
