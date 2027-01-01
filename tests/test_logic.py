from datetime import date
import pytest
from logic import calculate

D = date(2027, 1, 1)


def test_bedsheet_example_by_hand():
    # 12/day, 21-day lead time, 180 in stock, 7 safety days, PKR 3,500
    r = calculate(12, 21, 180, 7, 3500, D)
    assert r.safety_stock == 84                  # 12 x 7
    assert r.reorder_point == 336                # 12 x 21 + 84
    assert r.days_to_stockout == 15              # 180 / 12
    assert r.stockout_date == date(2027, 1, 16)
    assert r.status == "now" and r.reorder_by == D
    assert r.days_overdue == 13                  # (336 - 180) / 12
    assert r.gap_days == 6                       # 21 - 15
    assert r.shortfall_units == 72               # 12 x 6
    assert r.sales_at_risk == 252_000            # 72 x 3,500


def test_healthy():
    r = calculate(12, 21, 600, 7, 3500, D)
    assert (r.status, r.days_to_reorder, r.reorder_by) == ("healthy", 22, date(2027, 1, 23))
    assert r.sales_at_risk == 0


@pytest.mark.parametrize("stock,status", [
    (0, "now"), (335, "now"), (336, "now"), (337, "soon"), (420, "soon"), (431, "soon"), (432, "healthy")])
def test_status_edges(stock, status):
    assert calculate(12, 21, stock, 7, today=D).status == status


def test_past_reorder_point_but_safety_stock_covers_it():
    r = calculate(12, 21, 300, 7, 3500, D)
    assert r.status == "now" and r.shortfall_units == 0 and r.sales_at_risk == 0


def test_no_price_and_part_units():
    r = calculate(2.5, 10, 20, 7, None, D)
    assert r.sales_at_risk is None
    assert r.reorder_point == 43 and r.shortfall_units == 5   # 42.5 up; 25 - 20


def test_float_dust():
    assert calculate(0.1, 3, 0, 0, today=D).reorder_point == 1
    assert calculate(1.1, 10, 0, 0, today=D).reorder_point == 11


def test_far_future_has_no_date():
    r = calculate(0.1, 1, 1_000_000, today=D)
    assert r.reorder_by is None and r.stockout_date is None


@pytest.mark.parametrize("a", [(0, 5, 5), (-1, 5, 5), (1, -1, 5), (1, 5, -5)])
def test_bad_input(a):
    with pytest.raises(ValueError):
        calculate(*a)
