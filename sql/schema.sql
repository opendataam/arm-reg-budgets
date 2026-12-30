-- Schema of arm_reg_budgets.duckdb. Statements are split on semicolons, so comments must not contain them.
-- Descriptions of tables and columns are in data/reference/descriptions.csv.

CREATE TABLE dim_region (region_code VARCHAR PRIMARY KEY, site VARCHAR NOT NULL, url VARCHAR NOT NULL, name_hy VARCHAR NOT NULL, name_en VARCHAR NOT NULL, name_ru VARCHAR NOT NULL, center_en VARCHAR);

CREATE TABLE dim_community (community_id VARCHAR PRIMARY KEY, region_code VARCHAR NOT NULL REFERENCES dim_region (region_code), name_hy VARCHAR NOT NULL, name_en VARCHAR NOT NULL, name_ru VARCHAR NOT NULL, is_town BOOLEAN NOT NULL, territory_code VARCHAR, former_names VARCHAR);

CREATE TABLE dim_budget_line (line_code VARCHAR PRIMARY KEY, classification VARCHAR NOT NULL, parent_code VARCHAR, level INTEGER, article_code VARCHAR, name_hy VARCHAR NOT NULL, name_en VARCHAR NOT NULL, name_ru VARCHAR NOT NULL);

CREATE TABLE dim_measure (measure VARCHAR PRIMARY KEY, sort_order INTEGER NOT NULL, name_hy VARCHAR NOT NULL, name_en VARCHAR NOT NULL, name_ru VARCHAR NOT NULL);
CREATE TABLE dim_part (part VARCHAR PRIMARY KEY, name_hy VARCHAR NOT NULL, name_en VARCHAR NOT NULL, name_ru VARCHAR NOT NULL);
CREATE TABLE dim_statement (statement VARCHAR PRIMARY KEY, name_hy VARCHAR NOT NULL, name_en VARCHAR NOT NULL, name_ru VARCHAR NOT NULL);
CREATE TABLE dim_document_kind (kind VARCHAR PRIMARY KEY, name_hy VARCHAR NOT NULL, name_en VARCHAR NOT NULL, name_ru VARCHAR NOT NULL);

CREATE TABLE dim_indicator (indicator_id INTEGER PRIMARY KEY, name_hy VARCHAR NOT NULL, name_en VARCHAR, name_ru VARCHAR, unit VARCHAR NOT NULL, translation_method VARCHAR);

CREATE TABLE dim_item (item_id INTEGER PRIMARY KEY, name_hy VARCHAR NOT NULL, name_en VARCHAR, name_ru VARCHAR, translation_method VARCHAR);

CREATE TABLE dim_institution (institution_id VARCHAR PRIMARY KEY, region_code VARCHAR NOT NULL REFERENCES dim_region (region_code), name_hy VARCHAR NOT NULL, name_en VARCHAR NOT NULL, name_ru VARCHAR NOT NULL, institution_type VARCHAR NOT NULL, institution_key VARCHAR NOT NULL);

CREATE TABLE meta_document (document_id VARCHAR PRIMARY KEY, region_code VARCHAR NOT NULL, kind VARCHAR NOT NULL, in_scope BOOLEAN NOT NULL, title_hy VARCHAR, label_en VARCHAR, label_ru VARCHAR, page_title_hy VARCHAR, url VARCHAR NOT NULL, page_url VARCHAR, extension VARCHAR, format VARCHAR, http_status INTEGER, bytes BIGINT, sha256 VARCHAR, server_date DATE);
CREATE TABLE meta_document_link (document_id VARCHAR NOT NULL, kind VARCHAR NOT NULL, page_url VARCHAR NOT NULL, page_title_hy VARCHAR, title_hy VARCHAR, position INTEGER);
CREATE TABLE meta_file (file_id VARCHAR PRIMARY KEY, document_id VARCHAR NOT NULL, member_name VARCHAR, format VARCHAR, bytes BIGINT, sha256 VARCHAR, status VARCHAR, sheet_count INTEGER, page_count INTEGER, text_layer VARCHAR, error VARCHAR);
CREATE TABLE meta_sheet (sheet_id VARCHAR PRIMARY KEY, file_id VARCHAR NOT NULL, document_id VARCHAR NOT NULL, sheet_no INTEGER NOT NULL, sheet_name VARCHAR, title_hy VARCHAR, form VARCHAR NOT NULL, classification VARCHAR, unit VARCHAR, region_code VARCHAR, fiscal_year INTEGER, months INTEGER, as_of_date DATE, period_rule VARCHAR, source_rank INTEGER, community_id VARCHAR, institution_id VARCHAR, statement VARCHAR, version VARCHAR, target VARCHAR, status VARCHAR NOT NULL, value_count INTEGER, suspicious BOOLEAN NOT NULL);
CREATE TABLE meta_column (sheet_id VARCHAR NOT NULL, col_no INTEGER NOT NULL, label_hy VARCHAR, line_code VARCHAR, part VARCHAR, measure VARCHAR, column_year INTEGER);

CREATE TABLE fact_community_execution (region_code VARCHAR NOT NULL, community_id VARCHAR NOT NULL, fiscal_year INTEGER NOT NULL, months INTEGER NOT NULL, as_of_date DATE NOT NULL, line_code VARCHAR NOT NULL, part VARCHAR NOT NULL, measure VARCHAR NOT NULL, value DOUBLE NOT NULL, sheet_id VARCHAR NOT NULL, row_no INTEGER NOT NULL, col_no INTEGER NOT NULL);
CREATE TABLE fact_region_execution (region_code VARCHAR NOT NULL, fiscal_year INTEGER NOT NULL, months INTEGER NOT NULL, as_of_date DATE NOT NULL, line_code VARCHAR NOT NULL, part VARCHAR NOT NULL, measure VARCHAR NOT NULL, value DOUBLE NOT NULL, sheet_id VARCHAR NOT NULL, row_no INTEGER NOT NULL, col_no INTEGER NOT NULL);
CREATE TABLE fact_community_indicator (region_code VARCHAR NOT NULL, community_id VARCHAR NOT NULL, fiscal_year INTEGER NOT NULL, months INTEGER NOT NULL, as_of_date DATE NOT NULL, indicator_id INTEGER NOT NULL, reference_year INTEGER, part VARCHAR NOT NULL, measure VARCHAR NOT NULL, value DOUBLE NOT NULL, sheet_id VARCHAR NOT NULL, row_no INTEGER NOT NULL, col_no INTEGER NOT NULL);
CREATE TABLE fact_community_budget (region_code VARCHAR NOT NULL, community_id VARCHAR NOT NULL, fiscal_year INTEGER NOT NULL, months INTEGER NOT NULL, version VARCHAR NOT NULL, line_code VARCHAR NOT NULL, article_code VARCHAR, part VARCHAR NOT NULL, measure VARCHAR NOT NULL, value DOUBLE NOT NULL, sheet_id VARCHAR NOT NULL, row_no INTEGER NOT NULL, col_no INTEGER NOT NULL);
CREATE TABLE fact_institution_budget (region_code VARCHAR NOT NULL, institution_id VARCHAR, fiscal_year INTEGER NOT NULL, months INTEGER NOT NULL, statement VARCHAR NOT NULL, item_id INTEGER, article_code VARCHAR, item_no VARCHAR, measure VARCHAR NOT NULL, value DOUBLE NOT NULL, unit VARCHAR NOT NULL, sheet_id VARCHAR NOT NULL, row_no INTEGER NOT NULL, col_no INTEGER NOT NULL);
CREATE TABLE fact_region_budget (region_code VARCHAR NOT NULL, kind VARCHAR NOT NULL, fiscal_year INTEGER NOT NULL, months INTEGER NOT NULL, item_id INTEGER, article_code VARCHAR, program_code VARCHAR, item_no VARCHAR, measure VARCHAR NOT NULL, column_year INTEGER, column_label_hy VARCHAR, value DOUBLE NOT NULL, unit VARCHAR NOT NULL, sheet_id VARCHAR NOT NULL, row_no INTEGER NOT NULL, col_no INTEGER NOT NULL);
CREATE TABLE raw_cell (sheet_id VARCHAR NOT NULL, row_no INTEGER NOT NULL, col_no INTEGER NOT NULL, text_hy VARCHAR, number DOUBLE);

CREATE TABLE qc_issue (check_name VARCHAR NOT NULL, severity VARCHAR NOT NULL, region_code VARCHAR, sheet_id VARCHAR, subject VARCHAR, expected DOUBLE, found DOUBLE);
CREATE TABLE qc_summary (check_name VARCHAR PRIMARY KEY, checked BIGINT NOT NULL, passed BIGINT NOT NULL, description_hy VARCHAR NOT NULL, description_en VARCHAR NOT NULL, description_ru VARCHAR NOT NULL);
CREATE TABLE meta_build (key VARCHAR PRIMARY KEY, value VARCHAR);
