"""CLI entrypoint and interactive launcher for servercostindex-online."""

import argparse
import sys
from typing import List, Optional

from . import __version__
from .checks_firewall import run_firewall_audit
from .checks_gpu import run_gpu_audit
from .checks_vps import run_vps_audit
from .find import build_find_report
from .standards import build_standards_report
from .tco import build_llm_tco_report, build_vps_tco_report
from .ui import AuditReport, Theme, render_json, render_markdown, render_terminal


def _emit(report: AuditReport, args: argparse.Namespace, theme: Theme) -> int:
    if args.json:
        print(render_json(report))
    elif args.md:
        print(render_markdown(report))
    else:
        print(render_terminal(report, theme))

    if args.strict and report.has_critical():
        return 2
    return 0


def _print_banner_menu(theme: Theme) -> None:
    print("")
    print(theme.brand(f"  servercostindex-online v{__version__}") + theme.muted(" · Read-Only Day-1 Server & GPU Truth CLI"))
    print(theme.muted("  Zero telemetry · Pure Python stdlib · https://servercostindex.online"))
    print("")
    print(f"  {theme.bold('[1]')} {theme.brand('vps')}        15s oversell card (CPU gen, %steal, 4K IOPS, OOM, swap)")
    print(f"  {theme.bold('[2]')} {theme.brand('firewall')}   Detect Docker 0.0.0.0 UFW bypasses & exposed LLM/DB ports")
    print(f"  {theme.bold('[3]')} {theme.brand('gpu')}        Cloud GPU topology, CUDA/vLLM Error 803 & VRAM fit check")
    print(f"  {theme.bold('[4]')} {theme.brand('tco vps')}    24-month VPS TCO + Year-2 renewal cliff calculator")
    print(f"  {theme.bold('[5]')} {theme.brand('tco llm')}    Self-hosted GPU cost per 1M tokens calculator")
    print(f"  {theme.bold('[6]')} {theme.brand('find')}       Search top 5 matching VPS/GPU offers (15 req/day)")
    print(f"  {theme.bold('[7]')} {theme.brand('audit')}      Run all local audits (vps + firewall + gpu)")
    print("")


def _interactive_choose(theme: Theme) -> Optional[List[str]]:
    _print_banner_menu(theme)
    try:
        choice = input(theme.bold("  Select [1-7] or 'q' to quit: ")).strip().lower()
    except (EOFError, KeyboardInterrupt):
        print("")
        return None
    mapping = {
        "1": ["vps"],
        "vps": ["vps"],
        "2": ["firewall"],
        "firewall": ["firewall"],
        "3": ["gpu"],
        "gpu": ["gpu"],
        "4": ["tco", "vps", "--promo", "5.0", "--renewal", "12.0", "--ipv4", "2.0", "--backups-pct", "20"],
        "5": ["tco", "llm", "--hourly", "1.49", "--tps", "65", "--duty", "50"],
        "6": ["find", "4gb vps"],
        "find": ["find", "4gb vps"],
        "7": ["audit"],
        "audit": ["audit"],
    }
    if choice in ("q", "quit", "exit", ""):
        return None
    return mapping.get(choice)


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--md", "--markdown", dest="md", action="store_true", help="Output anonymized Markdown table for Reddit/GitHub")
    common.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    common.add_argument("--no-color", action="store_true", help="Disable ANSI colors")
    common.add_argument("--ascii", action="store_true", help="Use plain ASCII borders instead of Unicode")
    common.add_argument("--strict", action="store_true", help="Exit with code 2 if any critical issue is detected")

    parser = argparse.ArgumentParser(
        prog="sci",
        description="Read-only Day-1 Server & GPU Truth CLI (https://servercostindex.online)",
        parents=[common],
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    sub = parser.add_subparsers(dest="command")

    p_vps = sub.add_parser("vps", parents=[common], help="15s VPS oversell, %steal, 4K IOPS, and OOM check")
    p_vps.add_argument("--quick", action="store_true", help="Skip 4K fsync disk probe for instant output")
    p_vps.add_argument("--repeat", type=int, default=1, help="Repeat probe N times for median variance")

    sub.add_parser("firewall", parents=[common], help="Detect Docker-vs-UFW bypasses & exposed local AI/DB ports")
    sub.add_parser("gpu", parents=[common], help="Check NVIDIA GPU, PCIe/NVLink topo, CUDA/vLLM match & VRAM fit")

    p_std = sub.add_parser("standards", parents=[common], help="Show 8-group institutional standards & deviations (SCI-STD-2027.1)")
    p_std.add_argument("--priority", choices=["P0", "P1", "P2"], default=None, help="Filter by adoption priority")

    p_audit = sub.add_parser("audit", parents=[common], help="Run vps + firewall + gpu checks together")
    p_audit.add_argument("--quick", action="store_true", help="Skip 4K fsync disk probe")
    p_audit.add_argument("--repeat", type=int, default=1, help="Repeat VPS probe N times")

    p_tco = sub.add_parser("tco", parents=[common], help="Offline VPS 24m TCO & LLM $/1M-token calculators")
    tco_sub = p_tco.add_subparsers(dest="tco_mode")

    p_tco_vps = tco_sub.add_parser("vps", parents=[common], help="Calculate true 24-month VPS TCO + FinOps unit metrics")
    p_tco_vps.add_argument("--promo", type=float, required=True, help="Promo monthly price ($)")
    p_tco_vps.add_argument("--renewal", type=float, default=0.0, help="Post-promo renewal monthly price ($)")
    p_tco_vps.add_argument("--setup", type=float, default=0.0, help="One-time setup / activation fee ($)")
    p_tco_vps.add_argument("--credits", type=float, default=0.0, help="Guaranteed credits applied ($)")
    p_tco_vps.add_argument("--promo-months", type=int, default=12, help="Number of promo months (default: 12)")
    p_tco_vps.add_argument("--months", type=int, default=24, help="Total evaluation horizon in months (default: 24)")
    p_tco_vps.add_argument("--ipv4", type=float, default=0.0, help="Extra IPv4 monthly cost ($)")
    p_tco_vps.add_argument("--backups-pct", type=float, default=0.0, help="Backups surcharge %% (e.g. 20)")
    p_tco_vps.add_argument("--vat-pct", type=float, default=0.0, help="VAT / sales tax %% (e.g. 20)")
    p_tco_vps.add_argument("--vcpu", type=float, default=0.0, help="vCPU count for FinOps $/vCPU")
    p_tco_vps.add_argument("--ram", type=float, default=0.0, help="RAM in GB for FinOps $/GB")
    p_tco_vps.add_argument("--storage-gb", type=float, default=0.0, help="Storage in GB for FinOps $/TB")
    p_tco_vps.add_argument("--cpu-alloc", choices=["dedicated", "shared", "unknown"], default="unknown", help="Partition $/vCPU by CPU allocation")

    p_tco_llm = tco_sub.add_parser("llm", parents=[common], help="Calculate self-hosted GPU cost per 1M tokens")
    p_tco_llm.add_argument("--hourly", type=float, required=True, help="GPU hourly price ($/hr)")
    p_tco_llm.add_argument("--tps", type=float, required=True, help="Sustained batched tokens/sec")
    p_tco_llm.add_argument("--duty", type=float, default=50.0, help="Duty cycle %% (default: 50)")
    p_tco_llm.add_argument("--storage", type=float, default=0.0, help="Idle storage monthly cost ($)")

    p_find = sub.add_parser("find", parents=[common], help="Find top 5 matching VPS/GPU offers with fact-check URLs (15/day)")
    p_find.add_argument("query", nargs="*", help="Free-text spec query (e.g. 'cheap 4gb vps germany')")
    p_find.add_argument("--category", choices=["vps", "gpu", "dedicated", "cloud"], help="Server category")
    p_find.add_argument("--ram", type=float, dest="min_ram_gb", help="Minimum RAM in GB")
    p_find.add_argument("--location", help="Country/location code (e.g. DE, FR, US)")
    p_find.add_argument("--port25", action="store_true", help="Require open Port 25 (SMTP)")
    p_find.add_argument("--no-renewal-trap", action="store_true", help="Exclude plans with renewal price hikes")
    p_find.add_argument("--ipv4", action="store_true", help="Require included IPv4")
    p_find.add_argument("--lang", default="en", help="Language for fact-check URLs (default: en)")
    p_find.add_argument("--sort", choices=["price", "ram", "disk", "vcpu"], default=None, help="Sort 5 returned offers client-side")
    p_find.add_argument("--no-cache", action="store_true", help="Bypass 15-minute local query cache")
    p_find.add_argument("--compare", action="store_true", help="Render side-by-side 24m TCO, Port 25 & workload comparison")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    raw_args = list(sys.argv[1:] if argv is None else argv)

    if not raw_args:
        theme = Theme()
        if sys.stdin.isatty() and sys.stdout.isatty():
            chosen = _interactive_choose(theme)
            if not chosen:
                return 0
            raw_args = chosen
        else:
            _print_banner_menu(theme)
            parser.print_help()
            return 0

    args = parser.parse_args(raw_args)
    theme = Theme(no_color=args.no_color, ascii_only=args.ascii)

    if args.command == "vps":
        if not args.json and not args.md and sys.stderr.isatty() and not args.quick:
            sys.stderr.write(theme.muted("  Sampling CPU steal & 4K IOPS (~2s)...\r"))
            sys.stderr.flush()
        report = run_vps_audit(quick=getattr(args, "quick", False), repeat=getattr(args, "repeat", 1))
        if not report.next_commands:
            report.next_commands = [
                ("sci find \"4gb vps\" --no-renewal-trap", "Compare non-oversold plans with flat renewal"),
                ("sci tco vps --promo 5 --renewal 12", "Model 24-month renewal cliff"),
                ("sci firewall", "Audit Docker 0.0.0.0 UFW bypasses"),
            ]
        if sys.stderr.isatty():
            sys.stderr.write(" " * 45 + "\r")
            sys.stderr.flush()
        return _emit(report, args, theme)

    if args.command == "firewall":
        rep = run_firewall_audit()
        if not rep.next_commands:
            rep.next_commands = [
                ("sci vps --quick", "Check CPU %steal, OOM kills & swap"),
                ("sci audit --strict", "Run full audit with CI exit codes"),
                ("sci find \"4gb vps\" --port25", "Find providers with open Port 25"),
            ]
        return _emit(rep, args, theme)

    if args.command == "gpu":
        rep = run_gpu_audit()
        if not rep.next_commands:
            rep.next_commands = [
                ("sci tco llm --hourly 1.49 --tps 65", "Calculate self-hosted cost per 1M tokens"),
                ("sci find --category gpu --ram 24", "Compare live 24GB cloud GPU rates"),
                ("sci firewall", "Verify Ollama/vLLM ports aren't exposed"),
            ]
        return _emit(rep, args, theme)

    if args.command == "audit":
        exit_code = 0
        for rep in (
            run_vps_audit(quick=getattr(args, "quick", False), repeat=getattr(args, "repeat", 1)),
            run_firewall_audit(),
            run_gpu_audit(),
        ):
            rc = _emit(rep, args, theme)
            if rc != 0:
                exit_code = rc
        return exit_code

    if args.command == "standards":
        return _emit(build_standards_report(priority=getattr(args, "priority", None)), args, theme)

    if args.command == "find":
        q_text = " ".join(args.query).strip() if getattr(args, "query", None) else None
        rep = build_find_report(
            query_text=q_text,
            category=args.category,
            min_ram_gb=args.min_ram_gb,
            location=args.location,
            port_25=args.port25,
            no_renewal_trap=args.no_renewal_trap,
            ipv4=args.ipv4,
            lang=args.lang,
            sort_by=args.sort,
            no_cache=args.no_cache,
            compare=args.compare,
            theme=theme,
        )
        return _emit(rep, args, theme)

    if args.command == "tco":
        if args.tco_mode == "vps":
            rep = build_vps_tco_report(
                args.promo,
                args.renewal,
                args.ipv4,
                args.backups_pct,
                args.vat_pct,
                vcpu=getattr(args, "vcpu", 0.0),
                ram_gb=getattr(args, "ram", 0.0),
                storage_gb=getattr(args, "storage_gb", 0.0),
                cpu_alloc=getattr(args, "cpu_alloc", "unknown"),
                setup_fee=getattr(args, "setup", 0.0),
                credits=getattr(args, "credits", 0.0),
                months=getattr(args, "months", 24),
                promo_months=getattr(args, "promo_months", 12),
            )
            return _emit(rep, args, theme)
        if args.tco_mode == "llm":
            rep = build_llm_tco_report(args.hourly, args.tps, args.duty, args.storage)
            return _emit(rep, args, theme)
        parser.parse_args(["tco", "--help"])
        return 1

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
