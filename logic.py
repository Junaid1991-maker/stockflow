"""StockFlow reorder logic. Plain functions, no Streamlit, so every number can be checked by hand."""
from dataclasses import dataclass
from datetime import date, timedelta
from math import ceil, floor

SOON_DAYS = 7           # amber when the reorder date is this many days away or less
MAX_DATE_DAYS = 3650    # beyond ten years a calendar date means nothing


def _clean(x: float) -> float:
    """Remove float dust so 336.0000000001 is not rounded up to 337."""
    return round(x, 6)


@dataclass(frozen=True)
class Result:
    safety_stock: int          # units
    reorder_point: int         # units
    days_to_stockout: float
    stockout_date: date | None
    days_to_reorder: int       # whole days left before ordering (0 = today)
    days_overdue: int          # days since stock passed the reorder point
    reorder_by: date | None
    status: str                # "now", "soon" or "healthy"
    gap_days: float            # days with nothing to sell if ordered on reorder_by
    shortfall_units: int       # sales missed in that gap
    sales_at_risk: float | None  # None when no price was given


def calculate(daily_sales, lead_time_days, current_stock, safety_days=7,
              price=None, today=None) -> Result:
    if daily_sales <= 0:
        raise ValueError("Average daily sales must be more than zero.")
    if min(lead_time_days, current_stock, safety_days) < 0 or (price or 0) < 0:
        raise ValueError("Lead time, stock, safety days and price cannot be negative.")
    today = today or date.today()

    def on(days):
        return today + timedelta(days=days) if days <= MAX_DATE_DAYS else None

    # Part units round up: you cannot order or hold half a bedsheet set.
    safety_stock = ceil(_clean(daily_sales * safety_days))
    reorder_point = ceil(_clean(daily_sales * lead_time_days + daily_sales * safety_days))
    days_to_stockout = current_stock / daily_sales

    # Days round down, so the date is never later than the maths allows.
    raw_days = _clean((current_stock - reorder_point) / daily_sales)
    days_to_reorder = max(0, floor(raw_days))
    days_overdue = max(0, floor(-raw_days))

    if current_stock <= reorder_point:
        status = "now"
    elif days_to_reorder <= SOON_DAYS:
        status = "soon"
    else:
        status = "healthy"

    # Will stock run out before an order placed on the reorder-by date arrives?
    arrival = days_to_reorder + lead_time_days
    shortfall = max(0, ceil(_clean(arrival * daily_sales - current_stock)))
    gap_days = max(0.0, _clean(arrival - days_to_stockout))

    return Result(
        safety_stock, reorder_point, days_to_stockout, on(floor(_clean(days_to_stockout))),
        days_to_reorder, days_overdue, on(days_to_reorder), status, gap_days, shortfall,
        None if not price else shortfall * price,
    )
