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


if __name__ == "__main__":
    unittest.main()
