# servercostindex-online (`sci`)

**Read-only, zero-dependency Linux/macOS CLI to audit VPS noisy neighbors, Docker UFW firewall leaks, GPU/CUDA readiness, and 24-month server renewal costs.**

Pure Python 3.8+ standard library (`dependencies = []`). Never modifies `ufw`, `iptables`, `sshd_config`, or system files.

---

## Run in 5 Seconds (No System Pollution)

```bash
# Check CPU steal %, virtualization, 4K sync IOPS median, swap, and dmesg OOM kills
uvx servercostindex-online vps --repeat 3

# Check if Docker bypassed UFW or exposed Postgres/Redis/Ollama on 0.0.0.0
uvx servercostindex-online firewall

# Compare verified 4 GB VPS offers (Year-1 promo vs Year-2 renewal + 24m TCO + Port 25)
uvx servercostindex-online find "4gb vps" --compare

# Or inspect the 8-group standards & FinOps methodology offline
uvx servercostindex-online standards
```

*(Also installable via `pip install servercostindex-online` or `pipx run servercostindex-online vps`.)*

---

## Sample Terminal Output (`sci vps --repeat 3`)

```text
  servercostindex-online · Day-1 VPS Truth Card  Grade A (96/100)
  Host: Linux 6.8 · 4 vCPU · x86_64
  [PASS] CPU Silicon    4 vCPU · AMD EPYC 9354P (Modern Zen 4 / Zen 5)
  [PASS] CPU Steal      0.1% steal · 0.3% iowait (median N=3 · Median of 3 runs min=0.0% max=0.2%)
  [PASS] 4K Sync IOPS   14,820 IOPS (Median of 3 runs min=14,110 max=15,240)
  [PASS] RAM & Swap     3.8 GB RAM · 0 OOM kills since boot
  Standard: https://servercostindex.online/en/research/comparison-standard-2027/ (SCI-2027.1)
  Registry: https://servercostindex.online/en/standards-and-methodology/ · Repo: salalsall123-crypto/servercostindex-tco-tools · Zenodo: https://zenodo.org/records/25799183
```

---

## What Each Command Reads (Network & Privacy Disclosure)

| Command | Network Calls | What It Actually Reads | Method Basis |
| --- | --- | --- | --- |
| `sci vps [--repeat N]` | **0 (100% Offline)** | `/proc/cpuinfo`, `/proc/stat`, `systemd-detect-virt`, `256 x 4K` sync test in `/tmp` (deleted), `dmesg` | Multi-run median ([SPEC RG 2019](https://research.spec.org/fileadmin/user_upload/documents/rg_cloud/endorsed_publications/SPEC_RG_2019_Methodological_Principles_for_Reproducible_Performance_Evaluation_in_Cloud_Computing.pdf)) |
| `sci firewall` | **0 (100% Offline)** | `docker ps`, `ss -tulpn`, `ufw status` for `0.0.0.0` binds on ports `5432`, `6379`, `8000`, `11434` | Local socket/firewall cross-check |
| `sci gpu` | **0 (100% Offline)** | `nvidia-smi` GPU model, PCIe/NVLink topology, CUDA driver match, VRAM sizing | Local NVIDIA telemetry |
| `sci standards [--priority]` | **0 (100% Offline)** | Embedded 8-group standards index (`SCI-STD-2027.1`) | NIST, ISO/IEC, FinOps, IETF, SPEC |
| `sci tco vps` / `sci tco llm` | **0 (100% Offline)** | `TCO24` (with `--setup`, `--credits`, `--promo-months`, both renewal-jump % and effective-vs-promo %) + GPU `730h` all-in `$/1M` tokens (incl. storage) | [FinOps Unit Economics](https://www.finops.org/framework/) |
| `sci find "<query>" [--compare]` | **1 HTTPS GET** | Queries `https://servercostindex.online/api/cli-find/` (5 matching plans max, `15 req/day/IP`, 15m `/tmp` cache; DoH fallback via Google/Cloudflare if OS DNS fails) | [SCI-2027.1](https://servercostindex.online/en/research/comparison-standard-2027/) · [IETF RFC 5321](https://www.rfc-editor.org/rfc/rfc5321.html) / [6409](https://www.rfc-editor.org/rfc/rfc6409.html) |

---

## Comparison Rules Enforced in `sci find --compare`
1. **Never fabricate missing specs:** Unpublished values render as `"Not disclosed"` — never `0`, `"Unmetered"`, or `"Blocked"`.
2. **Promo vs. Renewal math:** `TCO24 = setup + (promo_m * promo) + (renew_m * renew) + (24 * addons) - credits`. Hourly GPU plans normalize at `730h/mo`.
3. **Port 25 Relay vs. Port 587 Submission:** Separates outbound TCP 25 relay ([RFC 5321](https://www.rfc-editor.org/rfc/rfc5321.html)) into explicit documented states (`Open`, `Toggle`, `Ticket`, `KYC`, `Blocked`, `Not disclosed`) distinct from Port 587 submission ([RFC 6409](https://www.rfc-editor.org/rfc/rfc6409.html)).
4. **Zero-markup dossiers:** Every returned row links directly to its dated verification dossier on `servercostindex.online`; no affiliate commissions or paid placements.

### Output Flags
- `--md` / `--markdown`: Anonymized Markdown table (masks public IPv4/IPv6 addresses) with definition links for GitHub/issues.
- `--json`: Structured JSON output including `"standard"` (`SCI-2027.1`, `SCI-STD-2027.1`, DOI) and `"citations"` (NIST, FinOps, IETF, SPEC, RIPE NCC).
- `--strict`: Exits with code `2` on any `[FAIL]` check.

---

## Open Specification & Verification Links
- **Video Walkthrough (YouTube):** [Install & Run Live VPS/TCO Checks (`youtu.be/3INfcYu5y3s`)](https://youtu.be/3INfcYu5y3s)
- **GitHub Specification Repo:** https://github.com/salalsall123-crypto/servercostindex-tco-tools
- **2027 Comparison Standard (`SCI-2027.1`):** https://servercostindex.online/en/research/comparison-standard-2027/
- **8-Group Standards Registry (`SCI-STD-2027.1`):** https://servercostindex.online/en/standards-and-methodology/
- **Verification Methodology & Corrections:** https://servercostindex.online/en/methodology/#corrections
- **Zenodo Record & DOI:** https://zenodo.org/records/25799183 (`doi:10.5281/zenodo.25799183` / https://doi.org/10.5281/zenodo.25799183)
- **Mirrors & Guides:** [GitLab](https://gitlab.com/salaeddi/servercostindex-online) · [Framagit (FR)](https://framagit.org/salaheddine/servercostindex-online) · [Bitbucket](https://bitbucket.org/servercostindex/servercostindex-online) · [Codeberg](https://codeberg.org/servercostindex1/servercostindex-online) · [Launchpad](https://launchpad.net/servercostindex-online) · [Qiita (JP)](https://qiita.com/servercostindex/items/f3b5a25a7f836dad3f90) · [Gitee (ZH)](https://gitee.com/salaeddi/codes/fdpc8mwb9j60snq3khe5i71)
- **Maintainer & Corrections:** `corrections@servercostindex.online` · **License:** MIT
