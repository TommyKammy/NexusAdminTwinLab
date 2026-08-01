from __future__ import annotations

from decimal import Decimal

import pytest

from nexus_admin_twin_lab.workflow import calculate_capacity_severity


@pytest.mark.parametrize(
    ("purchased", "assigned", "remaining", "percentage", "severity"),
    [
        (500, 474, 26, Decimal("5.200000"), "normal"),
        (500, 475, 25, Decimal("5.000000"), "normal"),
        (100000, 95001, 4999, Decimal("4.999000"), "critical"),
        (500, 500, 0, Decimal("0.000000"), "critical"),
        (500, 505, -5, Decimal("-1.000000"), "shortage"),
    ],
)
def test_capacity_boundary(purchased, assigned, remaining, percentage, severity):
    actual = calculate_capacity_severity(purchased=purchased, assigned=assigned)
    assert actual == (remaining, percentage, severity)


def test_invalid_purchased_quantity():
    with pytest.raises(ValueError, match="greater than zero"):
        calculate_capacity_severity(purchased=0, assigned=0)
