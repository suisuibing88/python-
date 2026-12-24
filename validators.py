from datetime import datetime
from decimal import Decimal, InvalidOperation


def parse_amount(text):
    """把“12.50”变成 1250（分）；不合法就返回 None"""
    try:
        value = Decimal(text.strip())
    except InvalidOperation:
        return None
    if not value.is_finite() or value <= 0 or value >= 100_000_000:
        return None
    cents = value * 100
    if cents != int(cents):  # 超过两位小数
        return None
    return int(cents)


def is_valid_date(text):
    """检查是不是 2026-12-24 这种格式的真实日期"""
    try:
        parsed = datetime.strptime(text, "%Y-%m-%d")
    except ValueError:
        return False
    return parsed.strftime("%Y-%m-%d") == text
