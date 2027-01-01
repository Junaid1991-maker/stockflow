# StockFlow

A stock-out and reorder calculator for online textile sellers. Enter your sales rate, supplier lead time and current stock. It tells you when to reorder, when you run out, and the sales you could lose.

**Demo uses simulated data · nothing you enter is saved.** There is no login, database or tracking.

**[Open the live demo](https://stockflow-junaid.streamlit.app)** (if it is asleep, click the button to wake it)

![StockFlow page](docs/screenshot.png)

## The reorder logic

| Output | Rule |
|---|---|
| Safety stock | daily sales × safety days (default 7) |
| Reorder point | daily sales × lead time + safety stock |
| Days until stock-out | current stock ÷ daily sales |
| Days until reorder | (current stock − reorder point) ÷ daily sales |
| Units short | daily sales × days until the order arrives − current stock (never below 0) |
| Sales at risk | units short × selling price |

**Status:** red when stock is at or below the reorder point, amber when the reorder date is 7 days away or less, green otherwise.

**Rounding:** units round up and days round down, so the advice errs on the early side.

**Assumptions:** steady daily sales, and no order already on the way.

## Worked example (simulated)

A bedsheet set sells 12 a day at PKR 3,500. Lead time is 21 days, stock is 180 and the safety buffer is 7 days.

- Safety stock: 12 × 7 = 84
- Reorder point: 12 × 21 + 84 = **336 units**
- Stock-out: 180 ÷ 12 = **15 days**
- 180 is below 336, so **reorder now** (13 days late: 156 ÷ 12)
- New stock takes 21 days, so there are 6 empty days: 12 × 6 = 72 units short
- Sales at risk: 72 × 3,500 = **PKR 252,000**

## Files

- `app.py`: the Streamlit screen
- `logic.py`: the calculation
- `tests/`: automatic checks, including the example above

To run it on your own computer: `pip install -r requirements.txt`, then `streamlit run app.py`. For the tests: `pip install pytest`, then `python -m pytest`.

Built by M. Junaid Iqbal · [iamjunaidiqbal.com/ecommerce](https://iamjunaidiqbal.com/ecommerce)
