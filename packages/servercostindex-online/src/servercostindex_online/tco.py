"""Offline VPS 24-month TCO & LLM Cost-per-1M-Tokens calculators."""

from typing import Dict

from .ui import AuditReport, CheckItem, STATUS_INFO, STATUS_PASS, STATUS_WARN


def calculate_vps_tco(
    promo_monthly: float,
    renewal_monthly: float = 0.0,
    ipv4_monthly: float = 0.0,
    backups_pct: float = 0.0,
    vat_pct: float = 0.0,
    months: int = 24,
    promo_months: int = 12,
) -> Dict[str, float]:
    effective_renewal = renewal_monthly if renewal_monthly > 0 else promo_monthly
    yr1_base = promo_monthly * min(months, promo_months)
    yr2_base = effective_renewal * max(0, months - promo_months)
    addons_monthly = ipv4_monthly + (effective_renewal * (backups_pct / 100.0))
    subtotal = yr1_base + yr2_base + (addons_monthly * months)
    total = subtotal * (1.0 + vat_pct / 100.0)
    effective_monthly = total / max(1, months)
    cliff_pct = ((effective_renewal - promo_monthly) / promo_monthly * 100.0) if promo_monthly > 0 else 0.0
    return {
        "total_24m": round(total, 2),
        "effective_monthly": round(effective_monthly, 2),
        "cliff_pct": round(cliff_pct, 1),
        "addons_monthly": round(addons_monthly, 2),
    }


def calculate_llm_tco(
    hourly_usd: float,
    tokens_per_sec: float,
    duty_cycle_pct: float = 50.0,
    storage_monthly_usd: float = 0.0,
    hours_per_month: float = 730.0,
) -> Dict[str, float]:
    duty = max(0.01, min(1.0, duty_cycle_pct / 100.0))
    monthly_compute = hourly_usd * hours_per_month
    monthly_total = monthly_compute + storage_monthly_usd
    effective_tps = max(0.1, tokens_per_sec * duty)
    tokens_per_hour = effective_tps * 3600.0
    cost_per_1m = (hourly_usd / tokens_per_hour) * 1_000_000.0
    return {
        "monthly_total": round(monthly_total, 2),
        "cost_per_1m_tokens": round(cost_per_1m, 4),
        "monthly_millions": round((tokens_per_hour * hours_per_month) / 1_000_000.0, 2),
    }


def build_vps_tco_report(
    promo: float,
    renewal: float,
    ipv4: float,
    backups_pct: float,
    vat_pct: float,
) -> AuditReport:
    res = calculate_vps_tco(promo, renewal, ipv4, backups_pct, vat_pct)
    cliff = res["cliff_pct"]
    cliff_status = STATUS_FAIL_OR_WARN(cliff)
    items = [
        CheckItem("Advertised Promo", STATUS_INFO, f"${promo:.2f}/mo (Year 1)"),
        CheckItem(
            "Renewal Cliff",
            cliff_status,
            f"+{cliff:.1f}% jump (${renewal if renewal > 0 else promo:.2f}/mo in Year 2)",
            detail="Always budget on 24-month effective cost, not Year-1 promos." if cliff > 25 else "Flat or low-variance renewal.",
        ),
        CheckItem(
            "Add-ons (IPv4/Backups)",
            STATUS_INFO if res["addons_monthly"] == 0 else STATUS_WARN,
            f"+${res['addons_monthly']:.2f}/mo",
            detail=f"IPv4: ${ipv4:.2f}/mo · Backups: {backups_pct:.0f}%",
        ),
        CheckItem(
            "True 24-Mo Effective",
            STATUS_PASS,
            f"${res['effective_monthly']:.2f}/mo (${res['total_24m']:.2f} total over 24m)",
            detail=f"Includes {vat_pct:.0f}% VAT",
        ),
    ]
    return AuditReport(
        title="servercostindex-online · True 24-Month VPS TCO",
        subtitle="(offline math)",
        host_summary="24-Month Renewal & Add-on Audit",
        items=items,
        verdict=f"Real monthly cost is ${res['effective_monthly']:.2f}/mo (vs ${promo:.2f}/mo headline).",
        deep_link="https://servercostindex.online/en/",
        deep_link_label="Compare 24-mo TCO across providers",
        extra=res,
    )


def STATUS_FAIL_OR_WARN(cliff_pct: float) -> str:
    if cliff_pct >= 50.0:
        return STATUS_WARN
    return STATUS_PASS


def build_llm_tco_report(
    hourly: float,
    tps: float,
    duty: float,
    storage: float,
) -> AuditReport:
    res = calculate_llm_tco(hourly, tps, duty, storage)
    items = [
        CheckItem("Hourly GPU Rate", STATUS_INFO, f"${hourly:.2f}/hr (${hourly * 730:.0f}/mo @ 730h)"),
        CheckItem("Throughput & Duty", STATUS_INFO, f"{tps:.0f} tok/s · {duty:.0f}% duty cycle"),
        CheckItem("Idle Storage", STATUS_INFO, f"${storage:.2f}/mo"),
        CheckItem(
            "Effective $/1M Tokens",
            STATUS_PASS,
            f"${res['cost_per_1m_tokens']:.4f} / 1M tokens",
            detail=f"~{res['monthly_millions']:.1f}M tokens/mo · Total ${res['monthly_total']:.2f}/mo",
        ),
    ]
    return AuditReport(
        title="servercostindex-online · Self-Hosted LLM Token TCO",
        subtitle="(offline math)",
        host_summary="Hourly GPU vs API Break-Even",
        items=items,
        verdict=f"Effective cost is ${res['cost_per_1m_tokens']:.4f} per 1M tokens at {duty:.0f}% utilization.",
        deep_link="https://servercostindex.online/en/tools/llm-vram-calculator/",
        deep_link_label="Interactive LLM VRAM & GPU Calc",
        extra=res,
    )
