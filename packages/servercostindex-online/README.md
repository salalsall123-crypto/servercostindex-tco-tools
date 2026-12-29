# servercostindex-online (`sci`)

**Read-only, zero-dependency 15-second Day-1 Server & GPU Truth CLI.**

Built for engineers who want instant, screenshot-ready terminal diagnostics without `curl | bash` trust issues, PEP 668 `externally-managed-environment` errors, or bloated monitoring agents.

- **100% Read-Only:** Never edits `ufw`, `iptables`, `sshd_config`, or system files.
- **Zero Dependencies:** Pure Python 3.8+ standard library. Installs in <1 second.
- **Zero Telemetry:** Runs 100% locally. No background daemon, no phoning home.
- **Shareable Output:** Every command supports `--md` (auto-redacts public IPs for Reddit/GitHub/Slack) and `--json`.

---

## Quick Start (Zero System Pollution)

```bash
# Run instantly with uv (recommended on Ubuntu 24.04+ / Debian 12+)
uvx servercostindex-online vps

# Or with pipx
pipx run servercostindex-online firewall

# Or install locally
pip install servercostindex-online
sci audit
```

---

## Commands

| Command | What It Checks |
| --- | --- |
| `sci vps` | 15s oversell card: CPU silicon/gen, KVM vs OpenVZ/LXC, `%steal`, 4K sync IOPS, RAM/swap, inodes, `dmesg` OOM kills -> `A–F` grade |
| `sci firewall` | Cross-references `docker ps`, `ss -tulpn`, and `ufw` to catch `0.0.0.0` Docker UFW bypasses & exposed local AI/DB ports (`11434`, `8000`, `5432`, `6379`) |
| `sci gpu` | `nvidia-smi` GPU & PCIe/NVLink topology, Error 803 / `libcudnn` / Blackwell `sm_120` driver compatibility, and LLM VRAM capacity |
| `sci tco vps` | True 24-month VPS cost including Year-2 renewal cliffs, IPv4, 20% backups, and VAT |
| `sci tco llm` | Self-hosted GPU cost per 1M tokens at your real duty cycle |
| `sci audit` | Runs `vps`, `firewall`, and `gpu` together |

### Useful Flags
- `--md` / `--markdown`: Anonymized Markdown table (redacts public IPv4/IPv6 addresses) ready to paste into `r/VPS`, `r/selfhosted`, or GitHub Issues.
- `--json`: Clean machine-readable JSON.
- `--no-color` / `NO_COLOR=1`: Plain text output.
- `--ascii`: ASCII-only borders (`+`, `-`, `|`).
- `--strict`: Exit with code `2` on any `[FAIL]` finding (great for CI/CD).

---

## Live Interactive Calculators & Baselines
- VPS YABS & Oversell Analyzer: https://servercostindex.online/en/tools/yabs-node-analyzer/
- CUDA & vLLM Compatibility Matrix: https://servercostindex.online/en/tools/cuda-vllm-compatibility/
- LLM VRAM Calculator: https://servercostindex.online/en/tools/llm-vram-calculator/
- Global Server Cost Index: https://servercostindex.online

## License
MIT
