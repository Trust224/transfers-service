from decimal import Decimal, ROUND_HALF_UP

FEE_RATE = Decimal("0.03")
MIN_FEE = Decimal("2.00")

def calculate_fee(amount) -> Decimal:
    amount = Decimal(str(amount))
    fee = max(amount * FEE_RATE, MIN_FEE)
    return fee.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)