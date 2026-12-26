from vol import demo_chain, implied_vol, option_price, smile


def test_textbook_price():
    assert abs(option_price(100, 100, 1, 0.05, 0.2) - 10.4506) < 1e-3


def test_implied_vol_recovers_input():
    for kind in ("CE", "PE"):
        p = option_price(25000, 24500, 0.1, 0.065, 0.18, kind)
        assert abs(implied_vol(p, 25000, 24500, 0.1, 0.065, kind) - 0.18) < 1e-6


def test_impossible_price():
    assert implied_vol(200, 100, 100, 1, 0.05) is None


def test_demo_smile():
    table, F = smile(demo_chain(), 0.065)
    assert abs(F - 25000) < 1e-6
    assert table["iv"].iloc[0] > table["iv"].min()
