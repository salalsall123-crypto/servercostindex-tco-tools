# ServerCostIndex Evidence Matrix (`SCI-2027.1` & `SCI-STD-2027.1`)

**Last updated:** `2026-12-30` · **Canonical Repository:** [`salalsall123-crypto/servercostindex-tco-tools`](https://github.com/salalsall123-crypto/servercostindex-tco-tools) · **Zenodo DOI:** [`10.5281/zenodo.25799183`](https://doi.org/10.5281/zenodo.25799183)

> **Data Asset Policy (`SEC-03`):** This repository publishes schemas, formulas, audit controls, and authoritative citations **only**. Full multi-provider pricing catalogs remain protected behind rate-limited verification surfaces on [servercostindex.online](https://servercostindex.online) and are never exported in bulk.
> **Non-Endorsement Notice:** Adopting external computing, networking, or crawler specifications establishes methodological transparency and reproducible verification only—never certification, accreditation, or commercial endorsement by any institution.

---

## 1. Computing, Network, FinOps & Security Standards (`SCI-STD-2027.1`)

| ID | Priority | Institution | Status | Official Primary Source | Implementation & Boundary |
| --- | --- | --- | --- | --- | --- |
| `NIST-SP-800-145` | `P0` | NIST | Requirements implemented | https://csrc.nist.gov/pubs/sp/800/145/final | Enforces IaaS / Bare Metal / PaaS / GPU cohort boundaries (`schemas.py`, `pricing_engine.py`). |
| `ISO-IEC-22123-1` | `P0` | ISO/IEC | Reference adopted | https://www.iso.org/standard/82758.html | Cloud computing vocabulary (superseding withdrawn `ISO/IEC 17788:2014`). |
| `ISO-IEC-19086-1` | `P0` | ISO/IEC | Methodology adapted | https://www.iso.org/standard/67545.html | SLA uptime % & credit remedy tracking (marked `"Not disclosed"` when omitted). |
| `ISO-IEC-27001-27017` | `P0` | ISO/IEC | Reference adopted | https://www.iso.org/standard/27001 | Scoped to provider-disclosed trust-center certificates only. |
| `FINOPS-UNIT-ECON` | `P0` | FinOps Foundation | Requirements implemented | https://www.finops.org/framework/ | Partitioned `$/vCPU` (`dedicated` vs `shared`), `$/GB RAM`, `$/TB Storage`, `<=0`/missing guarded as `"Not disclosed"`. |
| `IETF-RFC-5321-SMTP` | `P0` | IETF | Requirements implemented | https://www.rfc-editor.org/rfc/rfc5321.html | Outbound TCP Port 25 SMTP relay taxonomy (`open_default`, `self_service_unblock`, `ticket_unblock`, `kyc_required`, `blocked`, `not_disclosed`). |
| `IETF-RFC-6409-8314` | `P0` | IETF | Requirements implemented | https://www.rfc-editor.org/rfc/rfc6409.html | Separates Port 587/465 authenticated submission & TLS ([RFC 8314](https://www.rfc-editor.org/rfc/rfc8314.html)) from Port 25 relay. |
| `RIPE-ATLAS-RIPESTAT` | `P0` | RIPE NCC | Methodology adapted | https://www.ripe.net/analyse/internet-measurements/ripe-atlas/about-ripe-atlas/ | BGP/ASN prefix reachability kept strictly separate from contractual NIC line speed guarantees. |
| `SPEC-RG-2019-03` | `P0` | SPEC Research Group | Methodology adapted | https://research.spec.org/fileadmin/user_upload/documents/rg_cloud/endorsed_publications/SPEC_RG_2019_Methodological_Principles_for_Reproducible_Performance_Evaluation_in_Cloud_Computing.pdf | Multi-run (`sci vps --repeat N`) median, min, and max spread reporting. |
| `SPEC-CLOUD-IAAS-2018` | `P0` | SPEC | Reference adopted (**Retired `2026-10-23`**) | https://www.spec.org/cloud_iaas2018/ | Studied historically; never claimed as an active benchmark program. |
| `MLCOMMONS-MLPERF` | `P1` | MLCommons | Methodology adapted | https://mlcommons.org/benchmarks/ | Discloses model, quantization, context, and batch sizing on `/tools/llm-vram-calculator/`. |
| `TPC-TRANSACTION-BENCH` | `P1` | TPC | Reference adopted | https://www.tpc.org/tpc_documents_current_versions/current_specifications5.asp | Price-per-outcome modeling principles without claiming audited TPC-C runs. |
| `CSA-CCM-V4-1` | `P1` | Cloud Security Alliance | Reference adopted | https://cloudsecurityalliance.org/research/cloud-controls-matrix | Records provider-disclosed STAR / CAIQ URLs cleanly by scope. |
| `UPTIME-TIER-STANDARDS` | `P1` | Uptime Institute | Reference adopted | https://uptimeinstitute.com/tier-certification/ | Facility-level certification boundary only; never inferred by country. |
| `CAIDA-TOPOLOGY-DATA` | `P2` | CAIDA | Reference adopted | https://asrank.caida.org/ | 2027-H2 AS relationship research roadmap. |
| `GSF-SCI-GREEN500` | `P2` | Green Software Foundation | Reference adopted | https://sci.greensoftware.foundation/ | 2027-H2 sustainability roadmap; zero guessed kWh values. |
| `CNCF-K8S-CONFORMANCE` | `P2` | CNCF | Reference adopted | https://www.cncf.io/training/certification/software-conformance/ | 2027-H2 managed Kubernetes conformance registry tracking. |
| `DMTF-REDFISH` | `P2` | DMTF | Reference adopted | https://www.dmtf.org/standards/redfish | Bare-metal hardware inventory vocabulary alignment. |

*(Full 21-entry machine-readable dataset with `known_deviations` and `forbidden_claims`: [`../standards-registry.json`](../standards-registry.json) · [Live Interactive Registry](https://servercostindex.online/en/standards-and-methodology/).)*

---

## 2. Publisher, Crawler & Structured-Data Authority Basis (`SCI-2027.1`)

| Ecosystem | Classification | Official Documentation URLs |
| --- | --- | --- |
| Google Search & AI Overviews | Official Platform Policy | [Reviews System](https://developers.google.com/search/docs/ranking/reviews-system) · [Write Quality Reviews](https://developers.google.com/search/docs/specialty/ecommerce/write-high-quality-reviews) · [Helpful Content](https://developers.google.com/search/docs/fundamentals/creating-helpful-content) · [Spam Policies](https://developers.google.com/search/docs/essentials/spam-policies) · [Structured Data](https://developers.google.com/search/docs/appearance/structured-data/sd-policies) · [Gen-AI Controls](https://developers.google.com/search/docs/fundamentals/gen-ai-controls) · [JS SEO Basics](https://developers.google.com/search/docs/crawling-indexing/javascript/javascript-seo-basics) |
| OpenAI (ChatGPT Search) | Official Crawler Policy | [OpenAI Bots Docs](https://developers.openai.com/api/docs/bots) · [OAI-SearchBot IP JSON](https://openai.com/searchbot.json) |
| Anthropic (Claude) | Official Crawler Policy | [Anthropic Crawler Help Center](https://support.anthropic.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler) |
| Microsoft Bing & Copilot | Official Policy + 2027 Migration | [Bing Webmaster Guidelines](https://www.bing.com/webmasters/help/webmaster-guidelines-30fba23a) · [IndexNow](https://www.indexnow.org/) |
| Schema.org | Open Vocabulary | [Dataset](https://schema.org/Dataset) · [TechArticle](https://schema.org/TechArticle) |
| DeepSeek & Alibaba Qwen | Engineering Transparency Disclosure | Explicitly disclosed as having **no published official crawler or ranking documentation (checked `2026-12-30`)**. |

---

## 3. Reproducible Verification Surfaces on `servercostindex.online`
- [2027 Server & Cloud Comparison Standard (`SCI-2027.1`)](https://servercostindex.online/en/research/comparison-standard-2027/)
- [8-Group Standards Registry (`SCI-STD-2027.1`)](https://servercostindex.online/en/standards-and-methodology/)
- [Verification Methodology & Corrections](https://servercostindex.online/en/methodology/#corrections)
- [Side-by-Side Comparison & FinOps Tool](https://servercostindex.online/en/tools/compare-plans/)
- [VPS Port 25 Policy Index (`RFC 5321` vs `RFC 6409`)](https://servercostindex.online/en/port-25/)
- [Public Bounded Verification Sample JSON (`SEC-03`)](https://servercostindex.online/api/public/sample-claims.json) · [llms.txt](https://servercostindex.online/llms.txt)
- [Video Tutorial Walkthrough (CLI Install & TCO Verification)](https://youtu.be/3INfcYu5y3s)
