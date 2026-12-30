"""The two long forms: the budget of one community and the estimate or report of an institution."""

from arm_reg_budgets.parsers import items, lineform


def test_budget_of_one_community(make):
    sheet = make([
        ["ՀԱՏՎԱԾ 1", None, None, None, None, None],
        ["ՀԱՄԱՅՆՔԻ ԲՅՈՒՋԵԻ ԵԿԱՄՈՒՏՆԵՐԸ", None, None, None, None, None],
        ["Տողի NN", "Եկամտատեսակները", "Հոդվածի NN", "Ընդամենը (ս.5+ս.6)", "այդ թվում`", None],
        [None, None, None, None, "վարչական մաս", "ֆոնդային մաս"],
        ["1", "2", "3", "4", "5", "6"],
        [1000, "ԸՆԴԱՄԵՆԸ ԵԿԱՄՈՒՏՆԵՐ (տող 1100 + տող 1200+տող 1300)", None, 150, 100, 50],
        [1100, "1. ՀԱՐԿԵՐ ԵՎ ՏՈՒՐՔԵՐ", 7100, 40, 40, None],
        [1110, "1.1 Գույքային հարկեր անշարժ գույքից", 7131, 30, 30, None],
        [1111, "Գույքահարկ շենքերի և շինությունների համար", None, 20, 20, None],
        [1112, "Հողի հարկ", None, 10, 10, None],
        [1120, "1.2 Գույքային հարկեր այլ գույքից", 7136, 10, 10, None],
        [1200, "2. ՊԱՇՏՈՆԱԿԱՆ ԴՐԱՄԱՇՆՈՐՀՆԵՐ", 7300, 90, 40, 50],
        [1300, "3. ԱՅԼ ԵԿԱՄՈՒՏՆԵՐ", 7400, 20, 20, None],
    ], [(3, 5, 3, 6)])
    records, info = lineform.parse(sheet)
    assert info["kind"] == "revenue"
    found = {(r.line_code, r.part): r.value for r in records}
    assert found["1000", "total"] == 150
    assert found["1000", "admin"] == 100
    assert found["1200", "fund"] == 50
    assert {r.measure for r in records} == {"plan_annual"}


def test_estimate_with_article_codes(make):
    sheet = make([
        ["ՆԱԽԱՀԱՇԻՎ", None, None, None],
        ["NN", "Ծախսերի անվանումը", "Հոդված", "Գումարը (հազար դրամ)"],
        ["1", "Աշխատողների աշխատավարձեր և հավելավճարներ", "4111", 1000],
        ["2", "Էներգետիկ ծառայություններ", "4212", 200],
        ["3", "Կոմունալ ծառայություններ", "4213", 30],
        ["4", "Կապի ծառայություններ", "4214", 12.5],
        ["5", "Գրասենյակային նյութեր և հագուստ", "4261", 7],
    ])
    records, info = items.parse(sheet)
    assert "ՆԱԽԱՀԱՇԻՎ" in info["head"]
    assert [(r.article_code, r.value) for r in records] == [("4111", 1000), ("4212", 200), ("4213", 30), ("4214", 12.5), ("4261", 7)]
    assert records[1].item == "Էներգետիկ ծառայություններ"
