# Tutorial 2: True 24-Month VPS & Cloud GPU TCO Auditing (`servercost-tco` & `servercostindex-online`)

Headline "$4.99/mo" VPS and "$1.49/hr" GPU prices hide Year-2 renewal cliffs (+76% to +151%), IPv4 surcharges, 20% automated backup fees, VAT, and idle storage costs.

This tutorial covers both of our PyPI packages:
1. **`servercost-tco`** (`https://pypi.org/project/servercost-tco/`)
2. **`servercostindex-online`** (`https://pypi.org/project/servercostindex-online/`)

---

## Quick Run (No Global Pip Pollution)

```bash
# Audit a VPS promo vs Year-2 renewal + IPv4 + 20% backups + 20% VAT:
uvx servercostindex-online tco vps \
  --promo 4.99 \
  --renewal 11.99 \
  --ipv4 2.00 \
  --backups-pct 20 \
  --vat-pct 20

# Audit self-hosted LLM cost per 1M tokens:
uvx servercostindex-online tco llm \
  --hourly 1.49 \
  --tps 65 \
  --duty 50 \
  --storage 15
```

## Example 1: Exposing a +140% Renewal Cliff (`tco vps`)
- Advertised Promo: `$4.99/mo` (Year 1)
- Renewal Cliff: `+140.3% jump ($11.99/mo in Year 2)`
- Add-ons: `+$4.40/mo` (`$2.00/mo` IPv4 + `20%` backups)
- **True 24-Month Effective Cost:** **`$15.47/mo` (`$371.17` over 24 months, incl. 20% VAT)**

## Example 2: Exporting JSON or Anonymized Markdown (`--md` / `--json`)
```bash
uvx servercostindex-online tco vps --promo 4.99 --renewal 11.99 --md
uvx servercostindex-online tco llm --hourly 1.49 --tps 65 --duty 50 --json
```

## Interactive Web Calculators
- **Global 24-Month VPS TCO Index:** https://servercostindex.online/en/
- **LLM VRAM & GPU Calculator:** https://servercostindex.online/en/tools/llm-vram-calculator/
- **YABS Oversold-Node Analyzer:** https://servercostindex.online/en/tools/yabs-node-analyzer/
- **CUDA & vLLM Compatibility Matrix:** https://servercostindex.online/en/tools/cuda-vllm-compatibility/
