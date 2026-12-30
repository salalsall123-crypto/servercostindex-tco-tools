"""Offline VPS 24-month TCO & LLM Cost-per-1M-Tokens calculators."""

from typing import Any, Dict, Optional

from .ui import AuditReport, CheckItem, STATUS_INFO, STATUS_PASS, STATUS_WARN


def calculate_vps_tco(
    promo_monthly: float,
    renewal_monthly: float = 0.0,
    ipv4_monthly: float = 0.0,
    backups_pct: float = 0.0,
    vat_pct: float = 0.0,
    months: int = 24,
    promo_months: int = 12,
    vcpu: float = 0.0,
    ram_gb: float = 0.0,
    storage_gb: float = 0.0,
    cpu_alloc: str = "unknown",
    setup_fee: float = 0.0,
    credits: float = 0.0,
) -> Dict[str, Any]:
    effective_renewal = renewal_monthly if renewal_monthly > 0 else promo_monthly
    yr1_base = promo_monthly * min(months, promo_months)
    yr2_base = effective_renewal * max(0, months - promo_months)
    addons_monthly = ipv4_monthly + (effective_renewal * (backups_pct / 100.0))
    subtotal = max(0.0, setup_fee + yr1_base + yr2_base + (addons_monthly * months) - credits)
    total = subtotal * (1.0 + vat_pct / 100.0)
    effective_monthly = total / max(1, months)
    cliff_pct = ((effective_renewal - promo_monthly) / promo_monthly * 100.0) if promo_monthly > 0 else 0.0
    effective_vs_promo_pct = ((effective_monthly - promo_monthly) / promo_monthly * 100.0) if promo_monthly > 0 else 0.0
    pos_eff = effective_monthly if effective_monthly > 0 else None
    alloc = cpu_alloc if cpu_alloc in ("dedicated", "shared") else "unknown"
    cost_per_vcpu: Optional[float] = round(pos_eff / vcpu, 2) if (pos_eff and vcpu > 0) else None
    cost_per_gb_ram: Optional[float] = round(pos_eff / ram_gb, 2) if (pos_eff and ram_gb > 0) else None
    cost_per_tb_storage: Optional[float] = (
        round(pos_eff / (storage_gb / 1000.0), 2) if (pos_eff and storage_gb > 0) else None
    )
    return {
        "total_24m": round(total, 2),
        "effective_monthly": round(effective_monthly, 2),
        "setup_fee": round(setup_fee, 2),
        "credits": round(credits, 2),
        "renewal_jump_pct": round(cliff_pct, 1),
        "cliff_pct": round(cliff_pct, 1),
        "effective_vs_promo_pct": round(effective_vs_promo_pct, 1),
        "addons_monthly": round(addons_monthly, 2),
        "cpu_allocation": alloc,
        "cost_per_vcpu": cost_per_vcpu,
        "cost_per_gb_ram": cost_per_gb_ram,
        "cost_per_tb_storage": cost_per_tb_storage,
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
    total_tokens = tokens_per_hour * max(1.0, hours_per_month)
    cost_per_1m = (monthly_total / total_tokens) * 1_000_000.0
    compute_only_cost_per_1m = (monthly_compute / total_tokens) * 1_000_000.0
    return {
        "monthly_total": round(monthly_total, 2),
        "cost_per_1m_tokens": round(cost_per_1m, 4),
        "compute_only_cost_per_1m_tokens": round(compute_only_cost_per_1m, 4),
        "monthly_millions": round(total_tokens / 1_000_000.0, 2),
    }


def build_vps_tco_report(
    promo: float,
    renewal: float,
    ipv4: float,
    backups_pct: float,
    vat_pct: float,
    vcpu: float = 0.0,
    ram_gb: float = 0.0,
    storage_gb: float = 0.0,
    cpu_alloc: str = "unknown",
    setup_fee: float = 0.0,
    credits: float = 0.0,
    months: int = 24,
    promo_months: int = 12,
) -> AuditReport:
    res = calculate_vps_tco(
        promo,
        renewal,
        ipv4,
        backups_pct,
        vat_pct,
        months=months,
        promo_months=promo_months,
        vcpu=vcpu,
        ram_gb=ram_gb,
        storage_gb=storage_gb,
        cpu_alloc=cpu_alloc,
        setup_fee=setup_fee,
        credits=credits,
    )
    cliff = res["renewal_jump_pct"]
    eff_vs_promo = res["effective_vs_promo_pct"]
    cliff_status = STATUS_FAIL_OR_WARN(cliff)
    renewal_eff = renewal if renewal > 0 else promo
    items = [
        CheckItem("Advertised Promo", STATUS_INFO, f"${promo:.2f}/mo (first {min(months, promo_months)}m)"),
        CheckItem(
            "Renewal Rate Jump (Yr 2 vs Promo)",
            cliff_status,
            f"+{cliff:.1f}% (${renewal_eff:.2f}/mo after promo vs ${promo:.2f}/mo promo)",
            detail="Measures headline renewal rate change, not 24-month effective average." if cliff > 25 else "Flat or low-variance renewal.",
        ),
        CheckItem(
            "Setup Fee & Credits",
            STATUS_INFO if (setup_fee == 0 and credits == 0) else STATUS_WARN,
            f"Setup: +${setup_fee:.2f} · Credits: -${credits:.2f}",
            detail="Included one-time setup fees and guaranteed credits per SCI-2027.1 TCO24.",
        ),
        CheckItem(
            "Add-ons (IPv4/Backups)",
            STATUS_INFO if res["addons_monthly"] == 0 else STATUS_WARN,
            f"+${res['addons_monthly']:.2f}/mo",
            detail=f"IPv4: ${ipv4:.2f}/mo · Backups: {backups_pct:.0f}%",
        ),
        CheckItem(
            f"True {months}-Mo Effective",
            STATUS_PASS,
            f"${res['effective_monthly']:.2f}/mo (${res['total_24m']:.2f} total · +{eff_vs_promo:.1f}% effective vs promo)",
            detail=f"Includes {vat_pct:.0f}% VAT · effective-vs-promo compares 24m blended average against promo rate",
        ),
    ]
    if vcpu > 0 or ram_gb > 0 or storage_gb > 0:
        vcpu_str = f"${res['cost_per_vcpu']:.2f} ({res['cpu_allocation']})" if res["cost_per_vcpu"] is not None else "Not disclosed"
        ram_str = f"${res['cost_per_gb_ram']:.2f}" if res["cost_per_gb_ram"] is not None else "Not disclosed"
        tb_str = f"${res['cost_per_tb_storage']:.2f}" if res["cost_per_tb_storage"] is not None else "Not disclosed"
        items.append(
            CheckItem(
                "FinOps Unit Economics",
                STATUS_INFO,
                f"$/vCPU: {vcpu_str} · $/GB RAM: {ram_str} · $/TB: {tb_str}",
                detail="Never compare dedicated core $/vCPU directly against shared vCPU.",
            )
        )
    return AuditReport(
        title="servercostindex-online · True 24-Month VPS TCO",
        subtitle="(offline math)",
        host_summary="24-Month Renewal & Add-on Audit",
        items=items,
        verdict=f"Real monthly cost is ${res['effective_monthly']:.2f}/mo (vs ${promo:.2f}/mo headline).",
        deep_link="https://servercostindex.online/en/",
        deep_link_label="Compare 24-mo TCO across providers",
        citation_keys=["finops_framework", "nist_800_145"],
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
        CheckItem("Idle Storage", STATUS_INFO, f"${storage:.2f}/mo (included in all-in $/1M tokens)"),
        CheckItem(
            "All-In $/1M Tokens",
            STATUS_PASS,
            f"${res['cost_per_1m_tokens']:.4f} / 1M tokens",
            detail=f"Compute-only: ${res['compute_only_cost_per_1m_tokens']:.4f}/1M · ~{res['monthly_millions']:.1f}M tokens/mo · Total ${res['monthly_total']:.2f}/mo",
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
        citation_keys=["finops_framework", "mlcommons"],
        extra=res,
    )
