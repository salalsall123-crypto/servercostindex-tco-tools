# Complete Hands-On Tutorial: `servercostindex-online` (`sci`)

`servercostindex-online` is a **100% read-only, zero-dependency Python CLI** that audits a fresh VPS, Docker host, or rented Cloud GPU in ~15 seconds—without installing bloat, modifying firewall/system configs, or phoning home.

This tutorial walks through **5 real-world scenarios** with runnable commands and actual outputs.

---

## Step 0: Run Without Polluting System Python

On Ubuntu 24.04+ and Debian 12+, `pip install` globally triggers `error: externally-managed-environment` (PEP 668). Use `uvx` or `pipx` to run in an isolated ephemeral environment:

```bash
# Option A: uv (fastest, ~1 second)
uvx servercostindex-online vps

# Option B: pipx
pipx run servercostindex-online vps

# Option C: install into your active venv / local user
pip install servercostindex-online
sci --help

# Option D (Windows): if Python is not on PATH, run via full Scripts path:
# C:\Users\<user>\AppData\Local\Programs\Python\Python315\Scripts\pip.exe install servercostindex-online
# C:\Users\<user>\AppData\Local\Programs\Python\Python315\Scripts\sci.exe --help
```

---

## Tutorial 6: Find Matching VPS & GPU Offers (`sci find` — New in `v0.2.0`)

Search the live ServerCostIndex catalog using natural language or structured flags. To protect data integrity and keep responses fast, the CLI API returns the **top 5 closest matches** (`15 requests/IP/day`) with direct **Fact-Check & Order** links to `servercostindex.online`:

```bash
# Natural-language query:
uvx servercostindex-online find "cheap 4 go vps" --md

# Structured GPU & VPS filters:
uvx servercostindex-online find --category gpu --ram 16
uvx servercostindex-online find --ram 8 --location DE --port25 --no-renewal-trap
```

**Real Output (`sci find "cheap 4 go vps" --md`):**

```markdown
| Check | Status | Result | Notes |
| --- | --- | --- | --- |
| #2 HostBrr · EPYC-4GBrr IPv4 NAT | PASS | 2.75 USD/mo (renew: 2.75 USD) · 1.0 vCPU · 4 GB RAM · 60.0 GB | Status: verified · Port 25: ticket_unblock · IPv4: no Fix: `Fact-check & Order: https://servercostindex.online/en/plans/hostbrr-epyc-4gbrr-ipv4-nat-vps-4gb/` |
| #3 HostBrr · Value 4GB | PASS | 3.0 EUR/mo (renew: 3.0 EUR) · 1.0 vCPU · 4 GB RAM · 30.0 GB | Status: verified · Port 25: ticket_unblock · IPv4: yes Fix: `Fact-check & Order: https://servercostindex.online/en/plans/hostbrr-value-4gb-vps-4gb/` |
| #5 OVHcloud · VPS-1 | PASS | 3.81 EUR/mo (renew: 3.81 EUR) · 2 vCPU · 4 GB RAM · 40 GB | Status: unverified · Port 25: ticket_unblock · IPv4: yes Fix: `Fact-check & Order: https://servercostindex.online/en/plans/ovhcloud-vps-1-vps-4gb/` |
| API Quota | INFO | 5/5 offers shown · 14/15 requests remaining today | |
```

---

## Tutorial 1: Audit a Fresh VPS for Overselling (`sci vps`)

**When to use it:** Immediately after provisioning a new KVM/VPS node (before migrating apps or databases).

**Command:**
```bash
uvx servercostindex-online vps
```

**What it tests (read-only):**
1. **CPU Silicon Generation:** Distinguishes modern AMD EPYC Zen 3/4/5 & Xeon Scalable from legacy 2013–2016 Xeon E5 v3/v4 or masked generic vCPUs.
2. **Virtualization:** Checks `systemd-detect-virt` / `/proc/cpuinfo` (`kvm` dedicated kernel vs `openvz`/`lxc` shared kernel).
3. **CPU Steal (`%st`) & `iowait`:** Samples `/proc/stat` to catch noisy-neighbor throttling.
4. **4K Sync Write IOPS:** Runs a safe, temporary 4K `fsync` probe in `/tmp` and cleans up immediately.
5. **RAM, Swap/zram, Disk & Inodes, and `dmesg` OOM History.**

**Example Output (Markdown mode `--md`, safe for Reddit/GitHub):**
```bash
uvx servercostindex-online vps --md
```

```markdown
### servercostindex-online · Day-1 VPS Truth Card — 84/100 (Grade B)
**Host:** `Linux 7.0.0-14-generic · 3 vCPU · x86_64`

| Check | Status | Result | Notes |
| --- | --- | --- | --- |
| CPU Silicon | WARN | 3 vCPU · Intel(R) Xeon(R) CPU E5-2683 v4 @ 2.10GHz | Class: Legacy Xeon E5/E3 (2013-2016 era) |
| Virtualization | PASS | kvm (dedicated kernel) |  |
| CPU Steal (%st) | PASS | 0.0% steal · 0.0% iowait | Healthy (<3% steal threshold). |
| RAM & Swap | PASS | 3.8 GB RAM · 4607 MB Swap | Available now: 1655 MB |
| Root Disk & Inodes | WARN | 85% disk used · 21% inodes used | Free: 4.3 GB |
| OOM Killer History | PASS | 0 OOM kills since boot |  |
```

> **Tip:** Public IPv4 and IPv6 addresses are **automatically redacted** (`203.0.x.x`) whenever you use `--md`.
> Want to compare your YABS/Geekbench results against peer baselines? Use the free web analyzer: https://servercostindex.online/en/tools/yabs-node-analyzer/

---

## Tutorial 2: Catch Silent Docker-vs-UFW Firewall Bypasses (`sci firewall`)

**The trap:** Even when `ufw status` says `active` and denies port `5432`, Docker's default `ports: ["5432:5432"]` binds `0.0.0.0:5432` via `iptables` **before** UFW's input chain—exposing Postgres, Redis, or Ollama to the public internet.

**Command:**
```bash
uvx servercostindex-online firewall
```

**What it checks:**
- `ufw status`
- `docker ps --format '{{.Names}}|{{.Ports}}'` for `0.0.0.0:` / `:::` bindings
- `ss -tulpn` for exposed local LLM/AI & DB ports (`11434` Ollama, `8000` vLLM, `8080`, `7860` Gradio, `5432` Postgres, `6379` Redis, `27017` MongoDB)

**Example Fix Printed When a Leak Is Found:**
```text
[✗] Docker: postgres     0.0.0.0:5432 -> 5432/tcp (BYPASSES UFW)
                         PostgreSQL database
                         Fix: In docker-compose.yml use: ports: ["127.0.0.1:5432:5432"]
```

**CI/CD Gate (`--strict`):**
```bash
# Exits with code 2 if any critical exposure is found:
uvx servercostindex-online firewall --strict --json
```

---

## Tutorial 3: Pre-Flight a Rented Cloud GPU (`sci gpu`)

**When to use it:** Right after SSHing into a RunPod, Vast.ai, Lambda, or bare-metal GPU box before spending paid hours pulling 70B weights.

**Command:**
```bash
uvx servercostindex-online gpu
```

**What it checks:**
1. GPU model, VRAM, PCIe Gen/Width (`nvidia-smi`).
2. Multi-GPU interconnect topology (`nvidia-smi topo -m` — NVLink/SXM vs PCIe-only).
3. Host driver vs CUDA/vLLM compatibility (flags CUDA Error 803 risks, Driver `<550` limits, and Blackwell `sm_120` Driver `>=570` requirement).
4. LLM quantization & context capacity estimate.

> Full interactive matrix & VRAM calculator: https://servercostindex.online/en/tools/cuda-vllm-compatibility/ and https://servercostindex.online/en/tools/llm-vram-calculator/

---

## Tutorial 4: Expose Hidden Year-2 Renewal Cliffs (`sci tco vps`)

**The trap:** A "$4.99/mo" VPS often jumps to `$11.99/mo` in Year 2, charges `$2.00/mo` for IPv4, `20%` for automated backups, and `20%` VAT.

**Command:**
```bash
uvx servercostindex-online tco vps \
  --promo 4.99 \
  --renewal 11.99 \
  --ipv4 2.00 \
  --backups-pct 20 \
  --vat-pct 20
```

**Real Output:**
```text
  ──────────────────────────────────────────────────────────────────
  servercostindex-online · True 24-Month VPS TCO  (offline math)
  ──────────────────────────────────────────────────────────────────
  Host: 24-Month Renewal & Add-on Audit

  [i] Advertised Promo       $4.99/mo (Year 1)
  [!] Renewal Cliff          +140.3% jump ($11.99/mo in Year 2)
                             Always budget on 24-month effective cost, not Year-1 promos.
  [!] Add-ons (IPv4/Backups) +$4.40/mo
                             IPv4: $2.00/mo · Backups: 20%
  [✓] True 24-Mo Effective   $15.47/mo ($371.17 total over 24m)
                             Includes 20% VAT
```

---

## Tutorial 5: Calculate Real Self-Hosted LLM Token Cost (`sci tco llm`)

Compare renting a `$1.49/hr` GPU at `65 tok/s` and `50%` utilization (with `$15/mo` persistent volume storage) against serverless API pricing:

**Command:**
```bash
uvx servercostindex-online tco llm --hourly 1.49 --tps 65 --duty 50 --storage 15
```

**Real Output:**
```text
  [i] Hourly GPU Rate        $1.49/hr ($1088/mo @ 730h)
  [i] Throughput & Duty      65 tok/s · 50% duty cycle
  [i] Idle Storage           $15.00/mo
  [✓] Effective $/1M Tokens  $12.7350 / 1M tokens
                             ~85.4M tokens/mo · Total $1102.70/mo
```

---

## Useful Flags Reference

| Flag | Purpose |
| --- | --- |
| `--md` / `--markdown` | Anonymized Markdown table for Reddit, GitHub Issues, or Slack |
| `--json` | Machine-readable JSON output for scripts & monitoring |
| `--strict` | Returns exit code `2` on any `[FAIL]` finding |
| `--no-color` | Plain text output (also respects `NO_COLOR=1`) |
| `--ascii` | ASCII-only borders (`+`, `-`, `|`) for legacy terminals |
| `--quick` | (`vps` / `audit`) Skips the 4K fsync disk probe for instant output |

- **PyPI:** https://pypi.org/project/servercostindex-online/
- **Web Tools & Live Index:** https://servercostindex.online
