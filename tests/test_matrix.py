from arm_reg_budgets.parsers.matrix import columns, measure_of


def test_total_admin_fund_under_one_line(make):
    """«Ընդամենը» under «տող 4000» is the total of line 4000, not line 8010 whose official name is the same word."""
    sheet = make([
        ["Անվանումը", "բյուջ տող 4000 ԸՆԴԱՄԵՆԸ ԾԱԽՍԵՐ", None, None, None, None, None, "ՎԱՐՉԱԿԱՆ ՄԱՍ", None, None, None, None, None],
        [None, None, None, None, None, None, None, "բյուջ տող 4700 ԱՅԼ ԾԱԽՍԵՐ", None, None, None, None, None],
        [None, "ԸՆԴԱՄԵՆԸ", None, "վարչական մաս", None, "ֆոնդային մաս", None, "ԸՆԴԱՄԵՆԸ", None, "վարչական մաս", None, "ֆոնդային մաս", None],
        [None, *["տարեկան ճշտված պլան", "փաստ"] * 6],
    ], [(1, 2, 2, 7), (1, 8, 1, 13), (2, 8, 2, 13), *((3, c, 3, c + 1) for c in range(2, 13, 2))])
    found = [(c.code, c.part, c.measure) for c in columns(sheet, 1, 1, 4)]
    assert found == [(code, part, measure) for code in ("4000", "4700") for part in ("total", "admin", "fund") for measure in ("plan_annual", "actual")]


def test_measure_of_a_caption():
    assert measure_of(["տող 1000", "փաստ. Կատ."]) == "actual"
    assert measure_of(["տող 1000", "կատ. %-ը"]) == "percent"
    assert measure_of(["տող 1000", "ծրագիր տարեկան"]) == "plan_annual"
    assert measure_of(["տող 1000", "ծրագիր 3 ամիս"]) == "plan_period"


def test_actual_column_without_a_caption_of_its_own(make):
    """The header has no merged cells: «փաստ» belongs to the line named over the plan on its left."""
    sheet = make([
        ["Անվանումը", "բյուջ տող 4000 ԸՆԴԱՄԵՆԸ ԾԱԽՍԵՐ", None, "(տող4130) ՓԱՍՏԱՑԻ ԱՊԱՀՈՎՈՒԹՅԱՆ ՎՃԱՐՆԵՐ", "ՍՈՑԻԱԼԱԿԱՆ (տող4131)", "(տող4212) Էներգետիկ ծառայություններ", None, "(տող4213) Կոմունալ ծառայություններ", None],
        [None, *["տարեկան ճշտված պլան", "փաստ"] * 4],
    ])
    found = [(c.code, c.measure) for c in columns(sheet, 1, 1, 2)]
    assert found == [(code, measure) for code in ("4000", "4130", "4212", "4213") for measure in ("plan_annual", "actual")]


def test_long_captions_over_both_columns(make):
    """Half of the captions go on over the actual column: they are still captions of the pair."""
    sheet = make([
        ["Անվանումը", "բյուջ տող 4000", None, "տող 4000 վարչական մաս", None, "տող 4000 ֆոնդային մաս", None, "(տող4130) ՓԱՍՏԱՑԻ", "ՍՈՑԻԱԼԱԿԱՆ (տող4131)", "(տող4230) ԱՅԼ", "ԾԱՌԱՅՈՒԹՅՈՒՆՆԵՐ (տող4231", "(տող4250) ԸՆԹԱՑԻԿ", "ՆՈՐՈԳՈՒՄ (տող4251",
         "(տող4260) ՆՅՈՒԹԵՐ", "(տող4261"],
        [None, *["տարեկան ճշտված պլան", "փաստ"] * 7],
    ])
    found = [(c.code, c.measure) for c in columns(sheet, 1, 1, 2)]
    assert found == [(code, measure) for code in ("4000", "4000", "4000", "4130", "4230", "4250", "4260") for measure in ("plan_annual", "actual")]
