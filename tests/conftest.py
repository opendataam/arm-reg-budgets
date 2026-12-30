import pytest

from arm_reg_budgets.parsers.grid import Sheet


@pytest.fixture
def make():
    """Sheet from rows of values: text, numbers and None for an empty cell. `merged` holds ranges (r1, c1, r2, c2)."""
    def build(rows, merged=()):
        text, num = {}, {}
        for r, row in enumerate(rows, 1):
            for c, value in enumerate(row, 1):
                if isinstance(value, str):
                    text[r, c] = value
                elif value is not None:
                    num[r, c] = float(value)
        return Sheet("file", 1, "sheet", True, text=text, num=num, merged=list(merged), max_row=len(rows), max_col=max(map(len, rows)))
    return build
