# 20-Point Hosting Comparison Audit Checklist (`CMP-01..20`)

Reference specification: [https://servercostindex.online/en/research/comparison-standard-2027/](https://servercostindex.online/en/research/comparison-standard-2027/)

- [ ] **CMP-01 (SSR HTML):** Initial HTTP 200 HTML contains `<h1>`, `<table>`, `TCO24` formula, primary links, and FAQs without JS.
- [ ] **CMP-02 (Snippets):** `<title>` `<= 60` chars and `<meta description>` `140-155` chars with verified scope/figures.
- [ ] **CMP-03 (Canonicals & Hreflang):** Self-canonical (`trailingSlash`), reciprocal localized `hreflang`, zero `3xx`/`noindex` in sitemap.
- [ ] **CMP-04 (Crawlers):** Search crawlers (`Googlebot`, `Bingbot`, `OAI-SearchBot`, `ChatGPT-User`, `Claude-SearchBot`, `Claude-User`) allowed cleanly; zero `NOARCHIVE`/`NOCACHE`.
- [ ] **CMP-05 (IndexNow & Sitemap):** Streaming IndexNow ping on update (Bing/Yandex) + truthful `<lastmod>` for Googlebot.
- [ ] **CMP-06 (Comparison Schema):** Multi-provider grids emit `WebPage` + `TechArticle` + `Dataset` + `BreadcrumbList` (never single-`Product` or fake `AggregateRating`).
- [ ] **CMP-07 (Tool Schema):** Calculators declare `SoftwareApplication` with `$0` `Offer` and visible pre-computed SSR benchmark table.
- [ ] **CMP-08 (`SEC-03` Data Guard):** APIs cap public list responses and expose zero bulk raw catalog dumps or cloaked doc links.
- [ ] **CMP-09 (Anti-Doorway):** Every indexed pair page provides `>= 3` pair-specific structural trade-offs.
- [ ] **CMP-10 (Zero-Price Guard):** Exclude `<= $0.00` promo credits and incomplete rows from paid rankings; guard division-by-zero.
- [ ] **CMP-11 (Anti-Fabrication):** Missing specs render `"Not disclosed"`, never `0`, `"No"`, or guessed values.
- [ ] **CMP-12 (Denominators):** Print exact numerator and documented denominator; never count `not_disclosed` as `open` or `blocked`.
- [ ] **CMP-13 (FX & Period Math):** Convert currencies using dated FX before subtraction; annualize `/yr ÷ 12` before `%` jump math; never multiply `/mo` by `730`.
- [ ] **CMP-14 (GPU & Workload Split):** Separate VRAM from system RAM, H100 SXM vs PCIe, Managed SLA vs P2P, and quarantine game-server/NAT SKUs.
- [ ] **CMP-15 (Provenance):** Attach `SCI-2026-*` Claim ID, evidence tier, `Last Checked` date, and direct official doc URL per row.
- [ ] **CMP-16 (Port 25 Taxonomy):** Use 6 explicit states: `open_default`, `self_service_toggle`, `ticket_unblock`, `kyc_required`, `blocked`, `not_disclosed`.
- [ ] **CMP-17 (Objectivity):** Zero unscoped `"best"`/`"cheapest"` claims; balanced wins + limitations per plan; zero meta-AI copy on buyer pages.
- [ ] **CMP-18 (Freshness):** Flag GPU prices `> 7` days and VPS/Dedicated prices `> 30` days old.
- [ ] **CMP-19 (Publisher Trust):** Link `/about/`, `/methodology/`, `/corrections/` changelog, and responsible maintainer from every comparison.
- [ ] **CMP-20 (Reproducibility):** Provide 1-line verification commands (`nc -vz`, RIPEstat `curl`, checkout VAT note) and 3-5 dated FAQs.
