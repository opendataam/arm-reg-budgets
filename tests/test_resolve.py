from arm_reg_budgets.resolve import keep_old_sheets, statement_period


def sheet(heading, title, **extra):
    return {"title_hy": heading, "doc_title": title, "member": None, "page_title": None, "kinds": ["institution_budget"], "file_id": "f", **extra}


def test_title_of_the_document_is_newer_than_the_heading():
    item = sheet("ՀԱՇՎԵՏՎՈՒԹՅՈՒՆ (01.01.2019-31.12.2019թթ)", "շեղումների մասին 01.01.2020-30.06.2020թթ ժամանակահատվածի համար")
    statement_period(item, "financial_results")
    assert (item["fiscal_year"], item["months"], item["period_rule"]) == (2020, 6, "title_differs")


def test_heading_is_exact_when_the_title_has_only_the_year():
    item = sheet("ՀԱՇՎԵՏՎՈՒԹՅՈՒՆ 01.01.2020թ. -- 30.09.2020 թ.", "Հաշվետվություն 2020 թվականի")
    statement_period(item, "financial_results")
    assert (item["fiscal_year"], item["months"], item["period_rule"]) == (2020, 9, "heading_differs")


def test_estimate_is_for_the_whole_year():
    item = sheet("Հաստատում եմ 15.01.2021թ.", "2021 թվականի նախահաշիվ")
    statement_period(item, "estimate")
    assert (item["fiscal_year"], item["months"]) == (2021, 12)


def test_older_sheet_of_the_same_workbook_keeps_its_period():
    title = "շեղումների մասին (01.01.2019 թ.-01.01.2020 թ. ժամանակահատվածի համար)"
    sheets = [sheet("01.01.2019 թ.-01.01.2020 թ.", title), sheet("01.01.2019 թ.-01.10.2019 թ.", title)]
    for item in sheets:
        statement_period(item, "financial_results")
    keep_old_sheets(sheets)
    assert [(s["months"], s["period_rule"]) for s in sheets] == [(12, "agreed"), (9, "stale_sheet")]
