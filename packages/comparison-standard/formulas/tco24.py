"""Reference TCO24 implementation for ServerCostIndex Comparison Standard (SCI-2027.1)."""

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Tco24Result:
    tco_24m: float
    effective_monthly: float
    renewal_jump_pct: Optional[float]


def calculate_tco24(
    setup: float = 0.0,
    promo_months: int = 0,
    promo_monthly: float = 0.0,
    renewal_monthly: float = 0.0,
    mandatory_addons_monthly: float = 0.0,
    guaranteed_credits: float = 0.0,
) -> Tco24Result:
    """Compute exact 24-month TCO and effective monthly price without division-by-zero."""
    if not 0 <= promo_months <= 24:
        raise ValueError("promo_months must be between 0 and 24")
    renewal_months = 24 - promo_months
    total = (
        setup
        + (promo_months * promo_monthly)
        + (renewal_months * renewal_monthly)
        + (24 * mandatory_addons_monthly)
        - guaranteed_credits
    )
    total = round(max(0.0, total), 2)
    eff = round(total / 24.0, 2)
    jump: Optional[float] = None
    if promo_monthly > 0 and promo_months > 0:
        jump = round(((renewal_monthly - promo_monthly) / promo_monthly) * 100.0, 2)
    elif renewal_monthly > 0:
        jump = 0.0
    return Tco24Result(tco_24m=total, effective_monthly=eff, renewal_jump_pct=jump)


if __name__ == "__main__":
    # Reference Models A, B, C from Comparison Standard SCI-2027.1
    assert calculate_tco24(setup=0, promo_months=0, promo_monthly=0, renewal_monthly=5.0, mandatory_addons_monthly=1.0).tco_24m == 144.0
    assert calculate_tco24(setup=10.0, promo_months=12, promo_monthly=3.99, renewal_monthly=11.99).tco_24m == 201.76
    assert calculate_tco24(setup=0, promo_months=12, promo_monthly=8.0, renewal_monthly=12.0, mandatory_addons_monthly=2.0, guaranteed_credits=20.0).tco_24m == 268.0
    print("SCI-2027.1 TCO24 reference checks: OK (Models A=$144.00, B=$201.76, C=$268.00)")
