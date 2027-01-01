"""StockFlow: stock-out and reorder calculator for online textile sellers."""
from datetime import datetime, timedelta
from html import escape
from zoneinfo import ZoneInfo

import altair as alt
import pandas as pd
import streamlit as st

from logic import SOON_DAYS, calculate

INDIGO, DENIM, GOLD, GREY = "#1B2A4A", "#3D5A80", "#8A6420", "#5B5F66"
COLOURS = {"now": "#B3261E", "soon": "#8A5A00", "healthy": "#2E6B3E"}
LABELS = {"now": "Reorder now", "soon": "Reorder soon", "healthy": "Healthy"}

st.set_page_config(page_title="StockFlow: reorder calculator", page_icon="📦", layout="wide")
st.html("<style>.block-container{max-width:1120px;padding-top:2.5rem}</style>")


def local_today():
    """The visitor's date, not the server's (free hosts run on UTC)."""
    try:
        return datetime.now(ZoneInfo(st.context.timezone)).date()
    except Exception:
        return datetime.now(ZoneInfo("Asia/Karachi")).date()


def nice(d):
    return f"{d:%a} {d.day} {d:%b %Y}" if d else "more than 10 years away"


def plural(n, word="day"):
    return f"{n:,g} {word}{'' if n == 1 else 's'}"


today = local_today()

st.title("StockFlow")
st.markdown("**When should you reorder, so your bestseller never runs out and your cash isn't stuck in extra stock?**")
st.info("Demo uses simulated data · nothing you enter is saved", icon=":material/lock:")

left, right = st.columns([1, 2], gap="large")

with left:
    st.subheader("Your product")
    product = st.text_input("Product name", "Cotton bedsheet set, king", max_chars=60, key="product")
    basis = st.radio("I know my sales", ["Per day", "Per month"], horizontal=True, key="basis")
    if basis == "Per day":
        daily = st.number_input("Average units sold per day", 0.1, 100_000.0, 12.0, 1.0, format="%.1f", key="daily")
    else:
        monthly = st.number_input("Units sold in 30 days", 3, 3_000_000, 360, 10, key="monthly")
        daily = monthly / 30
        st.caption(f"{monthly:,} ÷ 30 = {daily:,.1f} per day")
    stock = st.number_input("Current stock (units)", 0, 1_000_000, 180, 10, key="stock")
    lead = st.number_input("Supplier lead time (days)", 1, 365, 21, 1, key="lead",
                           help="From placing the order to stock ready to sell.")
    safety = st.number_input("Safety buffer (days)", 0, 180, 7, 1, key="safety",
                             help="Extra days of stock for late deliveries or a sudden jump in sales.")
    price = st.number_input("Selling price, PKR (optional)", 0, 10_000_000, 3500, 100, key="price",
                            help="Only used for the sales-at-risk figure. Leave at 0 to skip it.")

r = calculate(daily, lead, stock, safety, price or None, today)
colour = COLOURS[r.status]
arrival = r.days_to_reorder + lead

# ---- The answer in words -------------------------------------------------
if r.status == "now":
    headline = "Reorder now"
    late = f"Stock passed the reorder point about {plural(r.days_overdue)} ago. " if r.days_overdue else ""
    if stock == 0:
        detail = f"You are out of stock. If you order today, the new stock arrives in {plural(lead)}."
    elif r.shortfall_units:
        detail = (f"{late}If you order today, you still run out about {plural(round(r.gap_days, 1))} "
                  f"before the new stock arrives.")
    else:
        detail = f"{late}If you order today, your safety stock covers the wait."
elif r.reorder_by is None:
    headline, detail = "No reorder needed for years", "At this sales rate you hold more than 10 years of stock."
elif r.days_to_reorder == 0:
    headline, detail = "Reorder today", "Stock reaches the reorder point within a day."
else:
    headline = f"Reorder in {plural(r.days_to_reorder)}"
    detail = f"Order by {nice(r.reorder_by)} and the new stock arrives before you touch the safety stock."

tag = "" if r.status == "now" else f" · Status: {LABELS[r.status]}"

with right:
    st.html(f"""
    <div role="status" style="background:{colour};color:#fff;border-radius:10px;padding:20px 24px">
      <div style="font-size:15px">{escape(product) or "Your product"}{tag}</div>
      <div style="font:600 36px/1.15 Fraunces,Georgia,serif;margin:4px 0 8px">{headline}</div>
      <div style="font-size:16px;line-height:1.5">{detail}</div>
    </div>""")

    a, b = st.columns(2)
    a.metric("Reorder point", f"{r.reorder_point:,} units")
    b.metric("Days until stock-out", f"{r.days_to_stockout:,.1f}".removesuffix(".0"))
    a, b = st.columns(2)
    by = "Today" if r.days_to_reorder == 0 else (f"{r.reorder_by.day} {r.reorder_by:%b %Y}" if r.reorder_by else "10+ years")
    a.metric("Reorder by", by)
    b.metric("Sales at risk", "Add a price" if r.sales_at_risk is None else f"PKR {r.sales_at_risk:,.0f}",
             help="Units you would miss selling before the new order arrives × selling price.")

    # ---- Depletion chart --------------------------------------------------
    horizon = max(r.days_to_stockout, arrival) * 1.08
    top = max(stock, r.reorder_point) * 1.5 or 1
    xs = sorted({horizon * i / 60 for i in range(61)} | {r.days_to_stockout})
    line = pd.DataFrame({"day": xs})
    line["units"] = [max(0, stock - daily * x) for x in xs]
    line["date"] = [nice(today + timedelta(days=int(x))) if x <= 3650 else "" for x in xs]

    marks = [
        (r.days_to_reorder, "Order " + ("today" if r.days_to_reorder == 0 else "by this day"), INDIGO),
        (r.days_to_stockout, "Stock runs out", COLOURS["now"]),
        (arrival, "New stock arrives", DENIM),
    ]
    # Labels on the right half sit left of their line, latest one highest, so no label crosses a line.
    late = sorted((m for m in marks if m[0] > horizon / 2), key=lambda m: -m[0])
    early = sorted((m for m in marks if m[0] <= horizon / 2), key=lambda m: m[0])
    events = pd.DataFrame([
        {"day": d, "text": t, "c": c, "y": top * (0.96 - 0.09 * i), "late": d > horizon / 2}
        for i, (d, t, c) in enumerate(late + early)])
    x = alt.X("day:Q", title="Days from today", scale=alt.Scale(domain=[0, horizon], nice=False),
              axis=alt.Axis(grid=False, tickMinStep=1, tickCount=8))
    y = alt.Y("units:Q", title="Units in stock", scale=alt.Scale(domain=[0, top], nice=False),
              axis=alt.Axis(tickCount=5, gridColor="#E4DED2"))
    layers = []
    if r.gap_days > 0:
        layers.append(alt.Chart(pd.DataFrame([{"a": r.days_to_stockout, "b": arrival}]))
                      .mark_rect(color=COLOURS["now"], opacity=0.14)
                      .encode(x=alt.X("a:Q", scale=alt.Scale(domain=[0, horizon], nice=False)), x2="b:Q"))
    layers.append(alt.Chart(events).mark_rule(strokeWidth=1.5).encode(
        x="day:Q", y=alt.Y("y:Q"), y2=alt.datum(0), color=alt.Color("c:N", scale=None)))
    rop = pd.DataFrame([{"units": r.reorder_point, "day": 0, "t": f"Reorder point: {r.reorder_point:,} units"}])
    layers.append(alt.Chart(rop).mark_rule(strokeDash=[6, 4], color=GOLD, strokeWidth=1.5).encode(y="units:Q"))
    layers.append(alt.Chart(rop).mark_text(align="left", dx=6, dy=-9, fontSize=13, color=INDIGO)
                  .encode(x="day:Q", y="units:Q", text="t:N"))
    layers.append(alt.Chart(line).mark_line(color=DENIM, strokeWidth=3).encode(
        x=x, y=y, tooltip=[alt.Tooltip("date:N", title="Date"), alt.Tooltip("units:Q", title="Units left", format=",.0f")]))
    layers.append(alt.Chart(line).mark_point(size=250, opacity=0).encode(
        x="day:Q", y="units:Q",
        tooltip=[alt.Tooltip("date:N", title="Date"), alt.Tooltip("units:Q", title="Units left", format=",.0f")]))
    for is_late, align, dx in ((False, "left", 6), (True, "right", -6)):
        layers.append(alt.Chart(events[events.late == is_late]).mark_text(align=align, dx=dx, fontSize=13, color=INDIGO)
                      .encode(x="day:Q", y="y:Q", text="text:N"))
    st.markdown("**How your stock runs down**")
    st.altair_chart(alt.layer(*layers).properties(height=320).configure_view(stroke=None)
                    .configure_axis(labelFontSize=13, titleFontSize=13, titleFontWeight="normal",
                                    labelColor=GREY, titleColor=GREY), width="stretch", theme=None)
    if r.gap_days > 0:
        st.caption("Red area: days with nothing to sell before the new order arrives.")

    with st.expander("See the calculation"):
        gap = (f"| Units short | {arrival} × {daily:,.2f} − {stock:,} | **{r.shortfall_units:,}** |\n"
               if r.shortfall_units else "| Units short | New stock arrives in time | **0** |\n")
        st.markdown(
            "| Step | Working | Result |\n|---|---|---|\n"
            f"| Safety stock | {daily:,.2f} × {safety} days | **{r.safety_stock:,} units** |\n"
            f"| Reorder point | {daily:,.2f} × {lead} days + safety stock | **{r.reorder_point:,} units** |\n"
            f"| Days until stock-out | {stock:,} ÷ {daily:,.2f} | **{r.days_to_stockout:,.1f} days** |\n"
            f"| Days until reorder point | ({stock:,} − {r.reorder_point:,}) ÷ {daily:,.2f} | "
            f"**{(stock - r.reorder_point) / daily:,.1f} days** |\n" + gap +
            (f"| Sales at risk | {r.shortfall_units:,} × PKR {price:,} | **PKR {r.sales_at_risk:,.0f}** |" if price else ""))
        st.caption(f"Green turns amber when the reorder date is {SOON_DAYS} days away or less. "
                   "Assumes steady daily sales and no order already on the way.")

st.divider()
st.markdown("**Need help with your online store?** I'm M. Junaid Iqbal, a textile engineer. "
            "I set up online stores for product brands, including supplier and product checks for textiles.")
st.link_button("See my e-commerce services", "https://iamjunaidiqbal.com/ecommerce", type="primary")
