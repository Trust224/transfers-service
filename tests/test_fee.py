import pytest
from decimal import Decimal
from app.fee import calculate_fee

@pytest.mark.parametrize("amount, expected", [
    (10.00, "2.00"), (50.00, "2.00"), (66.67, "2.00"),
    (100.00, "3.00"), (1000.00, "30.00"),
])
def test_expected_fees(amount, expected):
    assert calculate_fee(amount) == Decimal(expected)