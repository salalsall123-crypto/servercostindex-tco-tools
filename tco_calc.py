import argparse


def calculate_tco(promo_price: float, promo_months: int, renewal_price: float, setup_fee: float = 0.0, extra_ipv4_monthly: float = 0.0, horizon_months: int = 24) -> dict:
    promo_term = min(promo_months, horizon_months)
    renewal_term = max(0, horizon_months - promo_term)
    total_tco = setup_fee + (promo_price * promo_term) + (renewal_price * renewal_term) + (extra_ipv4_monthly * horizon_months)
    jump_pct = ((renewal_price - promo_price) / promo_price * 100.0) if promo_price > 0 else 0.0
    return {"horizon_months": horizon_months, "total_tco": round(total_tco, 2), "effective_monthly": round(total_tco / horizon_months, 2), "renewal_jump_pct": round(jump_pct, 2)}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="Calculate 24-month Server TCO including renewal jump.")
    p.add_argument("--promo", type=float, required=True)
    p.add_argument("--promo-months", type=int, default=12)
    p.add_argument("--renewal", type=float, required=True)
    p.add_argument("--setup", type=float, default=0.0)
    p.add_argument("--extra-ipv4", type=float, default=0.0)
    p.add_argument("--months", type=int, default=24)
    a = p.parse_args()
    print(calculate_tco(a.promo, a.promo_months, a.renewal, a.setup, a.extra_ipv4, a.months))
