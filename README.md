# ServerCostIndex TCO & Infrastructure Verification Tools

Lightweight, zero-dependency utilities for calculating **24-month Total Cost of Ownership (TCO)**, **730-hour GPU monthly normalization**, and **outbound Port 25 (SMTP) reachability** before deploying production workloads.

Built by **[ServerCostIndex](https://servercostindex.online/en/)** — an independent, zero-affiliate infrastructure intelligence directory ([Methodology](https://servercostindex.online/en/methodology/)).

## Live Web Tools (Free, No Paywall)
- **[Global Infrastructure, VPS & GPU Price Map](https://servercostindex.online/en/tools/global-infrastructure-map/)** — Filter 7,270+ explicitly located offers across 47 global hubs by 24m TCO, Port 25 policy, and EU sovereignty.
- **[24-Month Server TCO Calculator](https://servercostindex.online/en/calculator/)** — Expose renewal price cliffs (`Setup + Promo + Renewal`).
- **[Port 25 & KYC Policy Checker](https://servercostindex.online/en/tools/port-25-kyc-checker/)** — Separate open-by-default, self-service, ticket-gated, and blocked SMTP providers.
- **[LLM VRAM Calculator](https://servercostindex.online/en/tools/llm-vram-calculator/)** — Size model weights + KV-cache across quantizations.
- **[IP Subnet & BYOIP Calculator](https://servercostindex.online/en/tools/ip-subnet-calculator/)** — Model extra IPv4 vs. `/24` BYOIP break-even.

## Quick Usage
```bash
python tco_calc.py --promo 12.99 --promo-months 12 --renewal 28.99
bash port25_check.sh
```

## Key 2026 Empirical Findings
- **Renewal Trap Study (1,060 plans):** 74.7% of audited VPS plans (384/514) increase at renewal vs. 2.9% of Cloud plans (13/452) — [Full Study](https://servercostindex.online/en/guides/vps-vs-cloud-renewal-trap-study/).
- **Extra IPv4 Spread (212 offers):** 10x monthly spread (`0.50 EUR/mo` to `5.00 EUR/USD/mo`), creating a `1,728 EUR` 24-month gap on a 16-IP stack — [Full Study](https://servercostindex.online/en/guides/extra-ipv4-pricing-gap-study/).
