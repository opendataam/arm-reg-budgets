import duckdb

from arm_reg_budgets.build import FINGERPRINT, closest_year, longest_rising


def test_longest_rising_leaves_out_the_report_that_falls():
    assert longest_rising([1.0, 2.0, 1.5, 3.0, 4.0]) in ({0, 1, 3, 4}, {0, 2, 3, 4})
    # one report too high: the others stay
    assert longest_rising([1.0, 2.0, 12.0, 3.0, 4.0]) == {0, 1, 3, 4}
    # a small correction is not a contradiction
    assert longest_rising([1.0, 2.0, 1.98, 3.0]) == {0, 1, 2, 3}
    assert longest_rising([]) == set()


def test_year_of_a_budget_posted_twice():
    assert closest_year(17339, {2018: 17339, 2019: 18921}, [2018, 2019]) == 2018
    assert closest_year(10462, {2016: 7592, 2017: 11578}, [2016, 2017]) == 2017
    assert closest_year(10462, {2017: 10462}, [2016, 2017]) == 2016
    assert closest_year(None, {}, [2016, 2017]) == 2016


def test_fingerprint_sees_values_that_stand_twice():
    def fingerprint(*values):
        rows = ", ".join(f"({row}, {col}, 'x', '1000', NULL, 'plan', 'total', {value})" for row, value in enumerate(values) for col in (4, 5))
        return duckdb.sql(f"SELECT {FINGERPRINT} FROM (VALUES {rows}) t(row_no, col_no, item, line_code, article_code, measure, part, value)").fetchall()

    assert fingerprint(4211.0, 7.5) == fingerprint(4211.0, 7.5)
    assert fingerprint(4211.0, 7.5) != fingerprint(5467.8, 7.5)
