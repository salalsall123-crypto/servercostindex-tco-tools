# ServerCostIndex Comparison Standard (`SCI-2027.1`)

Open JSON schema, deterministic `TCO24` reference formulas, and a 20-point audit checklist (`CMP-01..20`) for unbiased VPS, dedicated server, and cloud GPU comparisons.

**Canonical Specification:** [2027 Evidence-Backed Server & Cloud Comparison Standard (`SCI-2027.1`)](https://servercostindex.online/en/research/comparison-standard-2027/)  
**8-Group Standards Registry:** [Institutional Standards & Methodology (`SCI-STD-2027.1`)](https://servercostindex.online/en/standards-and-methodology/)  
**Live Comparison Tool:** [ServerCostIndex Side-by-Side Comparator](https://servercostindex.online/en/tools/compare-plans/)  
**Zenodo DOI:** `10.5281/zenodo.25799183`  
**Video Walkthrough (YouTube):** [CLI Installation & TCO24 Live Test](https://youtu.be/3INfcYu5y3s)  
**CLI Tool (PyPI):** `pip install servercostindex-online && sci find "4gb vps" --compare`

> **Notice:** Compliance with published technical crawler, structured-data, and institutional methodology definitions establishes crawlability and reproducible verification—never certification, accreditation, or endorsement by any search engine, AI platform, standards body, or university. This repository intentionally contains **no proprietary provider catalog dumps** (`SEC-03`).

## What Is Included
- `schemas/comparison-record.schema.json` — Draft 2020-12 JSON Schema with 6-state Port 25 taxonomy, `"Not disclosed"` missing-field rules, and primary-source URL fields.
- `schemas/standards-registry.schema.json` & `standards-registry.json` — Draft 2020-12 JSON Schema & 21-entry registry (`SCI-STD-2027.1`) across 8 institutional groups (`P0=10`, `P1=6`, `P2=5`) with explicit `known_deviations` and `forbidden_claims`.
- `docs/EVIDENCE_MATRIX.md` — Complete 30+ authoritative primary-source URL matrix linking Google, OpenAI, Anthropic, Bing, Schema.org, NIST, ISO/IEC, FinOps, IETF RFC 5321/6409/8314, SPEC, MLCommons, CSA, Uptime Institute, and RIPE NCC.
- `formulas/tco24.py` & `formulas/tco24.ts` — Deterministic `TCO24 = setup + (promo_months * promo_monthly) + (renewal_months * renewal_monthly) + (24 * mandatory_addons) - guaranteed_credits` reference implementations with unit tests.
- `audit/20-point-audit-checklist.md`, `audit/validate_registry.py`, & `audit/check_sec03_leaks.py` — Auditable pre-publication checklist (`CMP-01..20`), zero-dependency registry validator, and `SEC-03` anti-leak scan.
- `CITATION.cff`, `codemeta.json`, `zenodo.json` — Open scholarly and software citation metadata (`doi:10.5281/zenodo.25799183`).

## Primary Documentation References
- [Google Search Central — Reviews System](https://developers.google.com/search/docs/ranking/reviews-system)
- [Google Search Central — Write High-Quality Reviews](https://developers.google.com/search/docs/specialty/ecommerce/write-high-quality-reviews)
- [Google Search Central — Structured Data Policies](https://developers.google.com/search/docs/appearance/structured-data/sd-policies)
- [OpenAI — Bots & Crawlers (`OAI-SearchBot` vs `GPTBot`)](https://developers.openai.com/api/docs/bots)
- [Anthropic — Web Crawler Help Center (`Claude-SearchBot`, `Claude-User`, `ClaudeBot`)](https://support.anthropic.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler)
- [Microsoft Bing — Webmaster Guidelines & IndexNow](https://www.bing.com/webmasters/help/webmaster-guidelines-30fba23a)
- [Schema.org Dataset Vocabulary](https://schema.org/Dataset)

## Open-Source Mirrors & Multilingual Guides
- **GitHub (CLI `v0.3.1` Source):** https://github.com/salalsall123-crypto/servercost-tco
- **Zenodo Record & DOI:** https://zenodo.org/records/25799183 (`doi:10.5281/zenodo.25799183`)
- **PyPI (`servercostindex-online`):** https://pypi.org/project/servercostindex-online/
- **GitLab Mirrors:** https://gitlab.com/salaeddi/comparison-standard · https://gitlab.com/salaeddi/servercostindex-online
- **Framagit Mirrors (FR):** https://framagit.org/salaheddine/comparison-standard · https://framagit.org/salaheddine/servercostindex-online
- **Bitbucket Mirror:** https://bitbucket.org/servercostindex/servercostindex-online
- **Codeberg Mirrors:** https://codeberg.org/servercostindex1/comparison-standard · https://codeberg.org/servercostindex1/servercostindex-online
- **Hugging Face Dataset:** https://huggingface.co/datasets/tradebordermai/servercostindex-comparison-standard-2027
- **Launchpad Project & Releases:** https://launchpad.net/servercostindex-online
- **Japanese Technical Guide (Qiita):** https://qiita.com/servercostindex/items/f3b5a25a7f836dad3f90
- **Simplified Chinese Mirrors:** [Gitee Public Gist](https://gitee.com/salaeddi/codes/fdpc8mwb9j60snq3khe5i71) · [Telegraph 中文指南](https://telegra.ph/ServerCostIndex-SCI-20271-服务器对比标准8大机构规范与-CLI-v030-中文指南-12-30)
