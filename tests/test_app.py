from streamlit.testing.v1 import AppTest


def run():
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not at.exception
    return at


def metrics(at):
    return {m.label: m.value for m in at.metric}


def test_opens_on_bedsheet_example():
    at = run()
    assert metrics(at) == {"Reorder point": "336 units", "Days until stock-out": "15",
                           "Reorder by": "Today", "Sales at risk": "PKR 252,000"}
    assert "nothing you enter is saved" in at.info[0].value


def test_edits_update_everything():
    at = run()
    at.number_input(key="stock").set_value(600).run()
    m = metrics(at)
    assert m["Days until stock-out"] == "50" and m["Sales at risk"] == "PKR 0" and m["Reorder by"] != "Today"
    at.radio(key="basis").set_value("Per month").run()
    assert metrics(at) == m                      # 360 / 30 = 12 a day


def test_extremes_do_not_crash():
    at = run()
    for k, v in [("price", 0), ("stock", 0), ("daily", 0.1), ("stock", 1_000_000), ("daily", 100_000.0),
                 ("safety", 0), ("lead", 365)]:
        at.number_input(key=k).set_value(v).run()
        assert not at.exception, (k, v)
    at.text_input(key="product").set_value("<script>x</script>").run()
    assert not at.exception
