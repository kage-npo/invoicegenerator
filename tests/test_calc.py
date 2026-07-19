from lib import calc


def test_single_10_percent_item():
    items = [{"item_name": "コンサル料", "quantity": 1, "unit_price": 100000, "tax_type": "10%"}]
    result = calc.calculate_totals(items)
    assert result["subtotal"] == 100000
    assert result["tax_amount"] == 10000
    assert result["total_amount"] == 110000


def test_mixed_tax_rates():
    items = [
        {"item_name": "デザイン費", "quantity": 1, "unit_price": 50000, "tax_type": "10%"},
        {"item_name": "書籍代", "quantity": 2, "unit_price": 1000, "tax_type": "8%"},
        {"item_name": "会費", "quantity": 1, "unit_price": 3000, "tax_type": "非課税"},
    ]
    result = calc.calculate_totals(items)
    # 10%: 50000 -> tax 5000 / 8%: 2000 -> tax 160 / 非課税: 3000 -> tax 0
    assert result["subtotal"] == 55000
    assert result["tax_amount"] == 5160
    assert result["total_amount"] == 60160


def test_round_half_up_boundary():
    # 125 * 0.10 = 12.5 -> 四捨五入で13になること（銀行丸めでは12になるため区別できる）
    items = [{"item_name": "端数テスト", "quantity": 1, "unit_price": 125, "tax_type": "10%"}]
    result = calc.calculate_totals(items)
    assert result["tax_amount"] == 13
    assert result["total_amount"] == 138


def test_blank_and_invalid_rows_are_ignored():
    items = [
        {"item_name": "", "quantity": 1, "unit_price": 1000, "tax_type": "10%"},
        {"item_name": "正しい行", "quantity": None, "unit_price": 1000, "tax_type": "10%"},
        {"item_name": "新規行", "quantity": float("nan"), "unit_price": float("nan"), "tax_type": "10%"},
        {"item_name": "有効行", "quantity": 2, "unit_price": 500, "tax_type": "10%"},
    ]
    result = calc.calculate_totals(items)
    assert len(result["items"]) == 1
    assert result["subtotal"] == 1000
    assert result["tax_amount"] == 100
