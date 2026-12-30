-- Views with names in three languages: v_<name> has *_hy, *_en, *_ru columns, so one view serves every language.

CREATE VIEW v_community_execution AS
SELECT f.region_code, r.name_hy AS region_hy, r.name_en AS region_en, r.name_ru AS region_ru, f.community_id, c.name_hy AS community_hy, c.name_en AS community_en, c.name_ru AS community_ru, c.is_town,
       f.fiscal_year, f.months, f.as_of_date, l.classification, f.line_code, l.parent_code, l.level, l.name_hy AS line_hy, l.name_en AS line_en, l.name_ru AS line_ru,
       f.part, p.name_hy AS part_hy, p.name_en AS part_en, p.name_ru AS part_ru, f.measure, m.name_hy AS measure_hy, m.name_en AS measure_en, m.name_ru AS measure_ru,
       f.value AS value_thousand_amd, f.sheet_id, f.row_no, f.col_no
FROM fact_community_execution f JOIN dim_region r USING (region_code) JOIN dim_community c USING (community_id) JOIN dim_budget_line l USING (line_code) JOIN dim_part p USING (part) JOIN dim_measure m USING (measure);

CREATE VIEW v_region_execution AS
SELECT f.region_code, r.name_hy AS region_hy, r.name_en AS region_en, r.name_ru AS region_ru, f.fiscal_year, f.months, f.as_of_date, l.classification, f.line_code, l.parent_code, l.level,
       l.name_hy AS line_hy, l.name_en AS line_en, l.name_ru AS line_ru, f.part, f.measure, m.name_hy AS measure_hy, m.name_en AS measure_en, m.name_ru AS measure_ru,
       f.value AS value_thousand_amd, f.sheet_id, f.row_no, f.col_no
FROM fact_region_execution f JOIN dim_region r USING (region_code) JOIN dim_budget_line l USING (line_code) JOIN dim_measure m USING (measure);

-- line 1392 also stands in the reports on expenditure, so it does not tell the last month of revenue
CREATE VIEW v_community_annual AS
SELECT region_code, region_hy, region_en, region_ru, community_id, community_hy, community_en, community_ru, is_town, fiscal_year, months, as_of_date, classification, line_code, line_hy, line_en, line_ru, part,
       max(value_thousand_amd) FILTER (WHERE measure = 'plan_annual') AS plan_thousand_amd,
       max(value_thousand_amd) FILTER (WHERE measure = 'actual') AS actual_thousand_amd
FROM (SELECT v.*, max(months) FILTER (WHERE line_code <> '1392') OVER (PARTITION BY region_code, fiscal_year, classification) AS last_month FROM v_community_execution v
      ANTI JOIN (SELECT sheet_id FROM meta_sheet WHERE suspicious) USING (sheet_id) WHERE measure IN ('plan_annual', 'actual'))
WHERE months = last_month GROUP BY ALL;

CREATE VIEW v_community_summary AS
SELECT region_code, region_hy, region_en, region_ru, community_id, community_hy, community_en, community_ru, is_town, fiscal_year,
       max(months) FILTER (WHERE line_code = '1000') AS revenue_months, max(months) FILTER (WHERE line_code IN ('2100', '4000')) AS expenditure_months,
       max(plan_thousand_amd) FILTER (WHERE line_code = '1000' AND part = 'total') AS revenue_plan,
       max(actual_thousand_amd) FILTER (WHERE line_code = '1000' AND part = 'total') AS revenue_actual,
       max(actual_thousand_amd) FILTER (WHERE line_code = 'M01' AND part = 'total') AS own_revenue_actual,
       coalesce(max(plan_thousand_amd) FILTER (WHERE line_code = '4000' AND part = 'total'), sum(plan_thousand_amd) FILTER (WHERE line_code = '4000' AND part <> 'total')) AS expenditure_plan,
       coalesce(max(actual_thousand_amd) FILTER (WHERE line_code = '4000' AND part = 'total'), sum(actual_thousand_amd) FILTER (WHERE line_code = '4000' AND part <> 'total')) AS expenditure_actual,
       max(actual_thousand_amd) FILTER (WHERE line_code = '4000' AND part = 'admin') AS administrative_expenditure_actual,
       max(actual_thousand_amd) FILTER (WHERE line_code = '4000' AND part = 'fund') AS fund_expenditure_actual
FROM v_community_annual WHERE line_code IN ('1000', '2100', '4000', 'M01') GROUP BY ALL;

CREATE VIEW v_community_indicator AS
SELECT f.region_code, r.name_hy AS region_hy, r.name_en AS region_en, r.name_ru AS region_ru, f.community_id, c.name_hy AS community_hy, c.name_en AS community_en, c.name_ru AS community_ru,
       f.fiscal_year, f.months, f.as_of_date, f.indicator_id, i.name_hy AS indicator_hy, i.name_en AS indicator_en, i.name_ru AS indicator_ru, i.unit, f.reference_year, f.part, f.measure, f.value, f.sheet_id, f.row_no, f.col_no
FROM fact_community_indicator f JOIN dim_region r USING (region_code) JOIN dim_community c USING (community_id) JOIN dim_indicator i USING (indicator_id);

CREATE VIEW v_community_budget AS
SELECT f.region_code, r.name_hy AS region_hy, r.name_en AS region_en, r.name_ru AS region_ru, f.community_id, c.name_hy AS community_hy, c.name_en AS community_en, c.name_ru AS community_ru, f.fiscal_year, f.months, f.version,
       l.classification, f.line_code, l.parent_code, l.level, l.name_hy AS line_hy, l.name_en AS line_en, l.name_ru AS line_ru, f.article_code, f.part, f.measure, f.value AS value_thousand_amd, f.sheet_id, f.row_no, f.col_no
FROM fact_community_budget f JOIN dim_region r USING (region_code) JOIN dim_community c USING (community_id) JOIN dim_budget_line l USING (line_code);

CREATE VIEW v_institution_budget AS
SELECT f.region_code, r.name_hy AS region_hy, r.name_en AS region_en, r.name_ru AS region_ru, f.institution_id, i.name_hy AS institution_hy, i.name_en AS institution_en, i.name_ru AS institution_ru, i.institution_type,
       f.fiscal_year, f.months, f.statement, s.name_hy AS statement_hy, s.name_en AS statement_en, s.name_ru AS statement_ru, f.item_id, t.name_hy AS item_hy, t.name_en AS item_en, t.name_ru AS item_ru,
       f.article_code, f.item_no, f.measure, m.name_hy AS measure_hy, m.name_en AS measure_en, m.name_ru AS measure_ru, f.value, f.unit,
       CASE f.unit WHEN 'amd' THEN f.value / 1000 WHEN 'million_amd' THEN f.value * 1000 ELSE f.value END AS value_thousand_amd, x.suspicious, f.sheet_id, f.row_no, f.col_no
FROM fact_institution_budget f JOIN meta_sheet x USING (sheet_id) JOIN dim_region r ON r.region_code = f.region_code LEFT JOIN dim_institution i ON i.institution_id = f.institution_id JOIN dim_statement s ON s.statement = f.statement LEFT JOIN dim_item t ON t.item_id = f.item_id JOIN dim_measure m ON m.measure = f.measure;

CREATE VIEW v_region_budget AS
SELECT f.region_code, r.name_hy AS region_hy, r.name_en AS region_en, r.name_ru AS region_ru, f.kind, k.name_hy AS kind_hy, k.name_en AS kind_en, k.name_ru AS kind_ru, f.fiscal_year, f.months,
       f.item_id, t.name_hy AS item_hy, t.name_en AS item_en, t.name_ru AS item_ru, f.article_code, f.program_code, f.item_no, f.measure, f.column_year, f.column_label_hy, f.value, f.unit, f.sheet_id, f.row_no, f.col_no
FROM fact_region_budget f JOIN dim_region r USING (region_code) JOIN dim_document_kind k USING (kind) LEFT JOIN dim_item t USING (item_id);

CREATE VIEW v_document AS
SELECT d.document_id, d.region_code, r.name_hy AS region_hy, r.name_en AS region_en, r.name_ru AS region_ru, d.kind, k.name_hy AS kind_hy, k.name_en AS kind_en, k.name_ru AS kind_ru, d.in_scope, d.title_hy, d.label_en, d.label_ru,
       d.url, d.http_status, d.format, d.bytes, s.sheets, s.loaded_sheets
FROM meta_document d JOIN dim_region r USING (region_code) JOIN dim_document_kind k USING (kind)
LEFT JOIN (SELECT document_id, count(*) AS sheets, count(*) FILTER (WHERE target IS NOT NULL) AS loaded_sheets FROM meta_sheet GROUP BY 1) s USING (document_id);

CREATE VIEW v_source AS
SELECT s.sheet_id, s.sheet_name, s.title_hy AS sheet_title_hy, f.member_name, d.document_id, d.title_hy AS document_title_hy, d.label_en, d.label_ru, d.url
FROM meta_sheet s JOIN meta_file f USING (file_id) JOIN meta_document d ON d.document_id = s.document_id;

CREATE VIEW v_coverage AS
SELECT region_code, name_hy AS region_hy, name_en AS region_en, name_ru AS region_ru, dataset, fiscal_year, periods, facts FROM (
    SELECT region_code, 'community_execution' AS dataset, fiscal_year, count(DISTINCT months) AS periods, count(*) AS facts FROM fact_community_execution GROUP BY ALL
    UNION ALL SELECT region_code, 'community_indicator', fiscal_year, count(DISTINCT months), count(*) FROM fact_community_indicator GROUP BY ALL
    UNION ALL SELECT region_code, 'community_budget', fiscal_year, count(DISTINCT months), count(*) FROM fact_community_budget GROUP BY ALL
    UNION ALL SELECT region_code, 'institution_budget', fiscal_year, count(DISTINCT months), count(*) FROM fact_institution_budget GROUP BY ALL
    UNION ALL SELECT region_code, 'region_budget', fiscal_year, count(DISTINCT months), count(*) FROM fact_region_budget GROUP BY ALL) JOIN dim_region USING (region_code);
