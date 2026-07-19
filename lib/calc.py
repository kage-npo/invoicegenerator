"""明細行から小計・消費税・合計金額を算出する。"""
from decimal import Decimal, ROUND_HALF_UP

TAX_RATES = {
    "10%": Decimal("0.10"),
    "8%": Decimal("0.08"),
    "非課税": Decimal("0"),
}

TAX_TYPES = list(TAX_RATES.keys())


def to_decimal(value):
    if value is None or value == "":
        return None
    if isinstance(value, float) and value != value:  # NaN（st.data_editorの新規空行対策）
        return None
    return Decimal(str(value))


def clean_items(raw_items):
    """数量・単価が未入力/不正な行を除外し、金額(Decimal)を付与した行リストを返す。"""
    cleaned = []
    for row in raw_items:
        qty = to_decimal(row.get("quantity"))
        unit_price = to_decimal(row.get("unit_price"))
        item_name = (row.get("item_name") or "").strip()
        tax_type = row.get("tax_type") or "10%"

        if qty is None or unit_price is None or not item_name:
            continue

        amount = qty * unit_price
        cleaned.append(
            {
                "item_name": item_name,
                "quantity": qty,
                "unit_price": unit_price,
                "tax_type": tax_type,
                "amount": amount,
            }
        )
    return cleaned


def round_half_up(value):
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def calculate_totals(raw_items):
    """明細行のリストから税区分ごとの小計・消費税・合計を算出する。

    Returns:
        dict: {
            "items": クレンジング済み明細（amount付与）,
            "group_subtotals": {tax_type: Decimal},
            "group_taxes": {tax_type: int},
            "subtotal": int,
            "tax_amount": int,
            "total_amount": int,
        }
    """
    items = clean_items(raw_items)

    group_subtotals = {t: Decimal("0") for t in TAX_TYPES}
    for item in items:
        group_subtotals[item["tax_type"]] += item["amount"]

    group_taxes = {
        t: round_half_up(group_subtotals[t] * TAX_RATES[t]) for t in TAX_TYPES
    }

    subtotal = round_half_up(sum(group_subtotals.values()))
    tax_amount = sum(group_taxes.values())
    total_amount = subtotal + tax_amount

    return {
        "items": items,
        "group_subtotals": group_subtotals,
        "group_taxes": group_taxes,
        "subtotal": subtotal,
        "tax_amount": tax_amount,
        "total_amount": total_amount,
    }
