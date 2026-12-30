"""Unit tests for servercostindex-online CLI, UX renderers, and diagnostics."""

import json
import unittest

from servercostindex_online.checks_firewall import parse_docker_public_ports, parse_ss_public_ports
from servercostindex_online.checks_gpu import estimate_vram_fit, evaluate_driver_cuda_matrix
from servercostindex_online.checks_vps import classify_cpu_generation
from servercostindex_online.cli import main
from servercostindex_online.find import parse_natural_query
from servercostindex_online.tco import calculate_llm_tco, calculate_vps_tco
from servercostindex_online.ui import (
    AuditReport,
    CheckItem,
    STATUS_FAIL,
    STATUS_PASS,
    Theme,
    redact_sensitive,
    render_json,
    render_markdown,
    render_terminal,
)


class TestServerCostIndexCLI(unittest.TestCase):
    def test_redact_sensitive_preserves_private_masks_public(self) -> None:
        raw = "Public 203.0.113.45 bound alongside 127.0.0.1 and 192.168.1.10 and 10.0.0.5"
        out = redact_sensitive(raw)
        self.assertIn("203.0.x.x", out)
        self.assertIn("127.0.0.1", out)
        self.assertIn("192.168.1.10", out)
        self.assertIn("10.0.0.5", out)

    def test_docker_and_ss_parsers(self) -> None:
        docker_out = "pg|0.0.0.0:5432->5432/tcp\ncaddy|127.0.0.1:8080->80/tcp"
        exposed = parse_docker_public_ports(docker_out)
        self.assertEqual(len(exposed), 1)
        self.assertEqual(exposed[0]["container"], "pg")
        self.assertEqual(exposed[0]["host_port"], "5432")

        ss_out = (
            "Netid State Recv-Q Send-Q Local Address:Port Peer Address:Port Process\n"
            'tcp LISTEN 0 128 0.0.0.0:11434 0.0.0.0:* users:(("ollama",pid=100,fd=3))\n'
            'tcp LISTEN 0 128 127.0.0.1:6379 0.0.0.0:* users:(("redis",pid=101,fd=4))\n'
        )
        ports = parse_ss_public_ports(ss_out)
        self.assertEqual(ports, [(11434, "ollama")])

    def test_gpu_matrix_and_vram(self) -> None:
        bad_bw = evaluate_driver_cuda_matrix("550.54", "NVIDIA RTX 5090")
        self.assertEqual(bad_bw["status"], STATUS_FAIL)
        ok_h100 = evaluate_driver_cuda_matrix("560.35", "NVIDIA H100 80GB")
        self.assertEqual(ok_h100["status"], STATUS_PASS)
        self.assertIn("70B", estimate_vram_fit(80))

    def test_cpu_classification(self) -> None:
        label, status = classify_cpu_generation("AMD EPYC 9654 96-Core Processor")
        self.assertEqual(status, STATUS_PASS)
        self.assertIn("Zen", label)

    def test_tco_math(self) -> None:
        vps = calculate_vps_tco(promo_monthly=5.0, renewal_monthly=12.0, ipv4_monthly=2.0, backups_pct=20.0, vat_pct=0.0)
        # Yr1: 60 + Yr2: 144 + Addons: (2.0 + 2.4)*24 = 105.6 => 309.6 / 24 = 12.90
        self.assertEqual(vps["total_24m"], 309.6)
        self.assertEqual(vps["effective_monthly"], 12.9)
        self.assertEqual(vps["cliff_pct"], 140.0)

        llm = calculate_llm_tco(hourly_usd=1.49, tokens_per_sec=65.0, duty_cycle_pct=50.0)
        self.assertGreater(llm["cost_per_1m_tokens"], 0)

    def test_renderers_and_cli_tco(self) -> None:
        rep = AuditReport(
            title="Test Audit",
            subtitle="(read-only)",
            host_summary="Linux 203.0.113.99",
            items=[CheckItem("Check", STATUS_PASS, "OK", "All good")],
            score=95,
            grade="A",
            verdict="Clean",
        )
        txt = render_terminal(rep, Theme(no_color=True, ascii_only=True))
        self.assertIn("95/100", txt)
        md = render_markdown(rep)
        self.assertIn("203.0.x.x", md)
        parsed = json.loads(render_json(rep))
        self.assertEqual(parsed["score"], 95)

        rc = main(["tco", "vps", "--promo", "5", "--renewal", "10", "--json"])
        self.assertEqual(rc, 0)

    def test_parse_natural_query(self) -> None:
        p = parse_natural_query("cheap 4 go vps 2 cpu germany kvm port 25")
        self.assertEqual(p["category"], "vps")
        self.assertEqual(p["min_ram_gb"], "4")
        self.assertEqual(p["location"], "DE")
        self.assertEqual(p["virtualization"], "kvm")
        self.assertEqual(p["port_25"], "open")

    def test_compare_table_compliance(self) -> None:
        from servercostindex_online.find import _build_compare_table, _calc_24m_tco_display
        sample = [
            {
                "provider": "HostA",
                "plan_name": "VPS-4",
                "currency": "EUR",
                "billing_period": "monthly",
                "promo_price": 4.0,
                "renewal_price": 8.0,
                "vcpu": 2,
                "ram_gb": 4,
                "storage_gb": 40,
                "port_25_policy": "unknown",
                "last_verified_at": "2026-12-30T10:00:00Z",
                "fact_check_url": "https://servercostindex.online/en/plans/hosta-vps4/",
            },
            {
                "provider": "HostB",
                "plan_name": "VPS-4B",
                "currency": "USD",
                "billing_period": "monthly",
                "promo_price": 5.0,
                "renewal_price": 5.0,
                "vcpu": 0,
                "ram_gb": 4,
                "storage_gb": None,
                "port_25_policy": "blocked",
                "last_verified_at": "2026-12-29T10:00:00Z",
                "fact_check_url": "https://servercostindex.online/en/plans/hostb-vps4b/",
            },
        ]
        tco_a, formula_a = _calc_24m_tco_display(sample[0])
        self.assertEqual(tco_a, "€144.00 EUR")
        self.assertIn("12 x €4.00 + 12 x €8.00", formula_a)
        tbl = _build_compare_table(sample, Theme(no_color=True, ascii_only=True))
        self.assertEqual(len(tbl.rows), 2)
        self.assertIn("Not disclosed", tbl.rows[0][5])
        self.assertIn("Blocked", tbl.rows[1][5])
        self.assertIn("Not disclosed", tbl.rows[1][4])

    def test_v030_standards_finops_and_repeat(self) -> None:
        from servercostindex_online.checks_vps import run_vps_audit
        from servercostindex_online.standards import build_standards_report
        import io
        from contextlib import redirect_stdout

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["standards", "--priority", "P0", "--json"])
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(parsed["extra"]["registry_version"], "SCI-STD-2027.1")
        self.assertEqual(parsed["extra"]["groups_shown"], 4)
        self.assertEqual(parsed["standard"]["standard_id"], "SCI-2027.1")
        self.assertGreaterEqual(len(parsed["citations"]), 4)

        rep = build_standards_report()
        self.assertEqual(rep.extra["groups_shown"], 8)

        # FinOps TCO with zero/None guards & partitioning
        tco_ok = calculate_vps_tco(promo_monthly=4.0, renewal_monthly=8.0, vcpu=2, ram_gb=4, storage_gb=80, cpu_alloc="dedicated")
        self.assertEqual(tco_ok["cpu_allocation"], "dedicated")
        self.assertEqual(tco_ok["cost_per_vcpu"], 3.0)
        self.assertEqual(tco_ok["cost_per_gb_ram"], 1.5)
        self.assertEqual(tco_ok["cost_per_tb_storage"], 75.0)

        tco_zero = calculate_vps_tco(promo_monthly=4.0, renewal_monthly=8.0, vcpu=0, ram_gb=0, storage_gb=0)
        self.assertIsNone(tco_zero["cost_per_vcpu"])
        self.assertIsNone(tco_zero["cost_per_gb_ram"])
        self.assertIsNone(tco_zero["cost_per_tb_storage"])

        vps_rep = run_vps_audit(quick=True, repeat=3)
        self.assertIn("vCPU", vps_rep.host_summary)

    def test_worked_examples_and_audit_fixes(self) -> None:
        from servercostindex_online.checks_vps import run_vps_audit
        import io
        from contextlib import redirect_stdout

        # Worked Example Model A: Flat $5/mo + $1/mo IPv4, no setup, no credits -> $144.00, $6.00/mo (+20.0% vs base)
        mod_a = calculate_vps_tco(promo_monthly=5.0, renewal_monthly=5.0, ipv4_monthly=1.0, promo_months=0, setup_fee=0.0, credits=0.0)
        self.assertEqual(mod_a["total_24m"], 144.0)
        self.assertEqual(mod_a["effective_monthly"], 6.0)
        self.assertEqual(mod_a["effective_vs_promo_pct"], 20.0)
        self.assertEqual(mod_a["renewal_jump_pct"], 0.0)

        # Worked Example Model B: $3.99 promo (12m), $11.99 renewal (12m), +$10 setup -> $201.76, $8.41/mo
        # Clarifies BOTH +200.5% renewal jump AND +110.7% 24m effective monthly vs promo
        mod_b = calculate_vps_tco(promo_monthly=3.99, renewal_monthly=11.99, setup_fee=10.0, credits=0.0)
        self.assertEqual(mod_b["total_24m"], 201.76)
        self.assertEqual(mod_b["effective_monthly"], 8.41)
        self.assertEqual(mod_b["renewal_jump_pct"], 200.5)
        self.assertEqual(mod_b["effective_vs_promo_pct"], 110.7)

        # Worked Example Model C: $8/mo (12m) -> $12/mo (12m), +$2/mo add-ons, -$20 credit -> $268.00, $11.17/mo
        mod_c = calculate_vps_tco(promo_monthly=8.0, renewal_monthly=12.0, ipv4_monthly=2.0, setup_fee=0.0, credits=20.0)
        self.assertEqual(mod_c["total_24m"], 268.0)
        self.assertEqual(mod_c["effective_monthly"], 11.17)
        self.assertEqual(mod_c["renewal_jump_pct"], 50.0)
        self.assertEqual(mod_c["effective_vs_promo_pct"], 39.6)

        # CLI end-to-end Model B check with --setup and --credits
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["tco", "vps", "--promo", "3.99", "--renewal", "11.99", "--setup", "10", "--credits", "0", "--json"])
        self.assertEqual(rc, 0)
        cli_b = json.loads(buf.getvalue())
        self.assertEqual(cli_b["extra"]["total_24m"], 201.76)
        self.assertEqual(cli_b["extra"]["effective_monthly"], 8.41)
        self.assertEqual(cli_b["extra"]["renewal_jump_pct"], 200.5)
        self.assertEqual(cli_b["extra"]["effective_vs_promo_pct"], 110.7)

        # Worked Example LLM GPU TCO: $2.89/hr, 50 tok/s, 50% duty, $100/mo storage, 730h -> $33.6332/1M all-in vs $32.1111/1M compute-only
        llm_ex = calculate_llm_tco(hourly_usd=2.89, tokens_per_sec=50.0, duty_cycle_pct=50.0, storage_monthly_usd=100.0)
        self.assertEqual(llm_ex["monthly_total"], 2209.7)
        self.assertEqual(llm_ex["monthly_millions"], 65.7)
        self.assertEqual(llm_ex["cost_per_1m_tokens"], 33.6332)
        self.assertEqual(llm_ex["compute_only_cost_per_1m_tokens"], 32.1111)

        # Ensure "SPEC N=" or "SPEC variance" never leaks as a benchmark claim
        vps_rep = run_vps_audit(quick=True, repeat=3)
        for item in vps_rep.items:
            self.assertNotIn("SPEC N=", item.detail or "")
            self.assertNotIn("SPEC N=", item.value or "")
            self.assertNotIn("SPEC variance", item.detail or "")


if __name__ == "__main__":
    unittest.main()
