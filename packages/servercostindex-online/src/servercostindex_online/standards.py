"""Offline 8-group institutional standards summary (SCI-STD-2027.1)."""

from typing import Dict, List, Optional

from .ui import AuditReport, CheckItem, STATUS_INFO, STATUS_PASS

STANDARDS_GROUPS: List[Dict[str, str]] = [
    {
        "priority": "P0",
        "group": "G2 · NIST & ISO/IEC",
        "title": "NIST SP 800-145 & ISO/IEC 22123-1 / 19086-1",
        "status": "Requirements implemented",
        "detail": "IaaS/Bare-Metal/PaaS classification, cloud vocabulary (22123-1 supersedes withdrawn 17788:2014), SLA concepts.",
    },
    {
        "priority": "P0",
        "group": "G3 · FinOps Foundation",
        "title": "FinOps Cloud Unit Economics & SCI-2027.1 TCO24",
        "status": "Requirements implemented",
        "detail": "Partitioned $/vCPU (dedicated vs shared), $/GB RAM, $/TB Storage, 730h GPU rule, explicit Not disclosed on <=0/None.",
    },
    {
        "priority": "P0",
        "group": "G4 · IETF & RIPE NCC",
        "title": "RFC 5321 (Port 25 Relay) / RFC 6409 (587) / RFC 8314 & RIPE Atlas",
        "status": "Requirements implemented",
        "detail": "6-state outbound Port 25 taxonomy kept separate from Port 587 submission; RIPEstat ASN/PTR vantage disclosure.",
    },
    {
        "priority": "P0",
        "group": "G1 · SPEC RG-2019-03",
        "title": "Reproducible Cloud Benchmarking (N>=5 median)",
        "status": "Methodology adapted",
        "detail": "Supports `--repeat N` multi-run median/min/max; SPEC Cloud IaaS 2018 is explicitly flagged Retired 2026-10-23.",
    },
    {
        "priority": "P1",
        "group": "G1 · TPC & MLCommons",
        "title": "TPC Price-Performance & MLPerf Inference Disclosure",
        "status": "Methodology adapted",
        "detail": "Discloses model, precision, batch/context in GPU VRAM & tok/s TCO; never implies audited MLPerf submission.",
    },
    {
        "priority": "P1",
        "group": "G3 & G2 · Security & Uptime",
        "title": "CSA CCM v4.1 / STAR, ISO 27001 & Uptime Tier Scope",
        "status": "Reference adopted",
        "detail": "Facility/product scope boundary enforced; never generalizes one data center Tier or ISO certificate globally.",
    },
    {
        "priority": "P1",
        "group": "G1 & G8 · Open Benchmarks",
        "title": "Phoronix Test Suite & PerfKitBenchmarker",
        "status": "Reference adopted",
        "detail": "Reproducible benchmark tool names, test dates, and hardware disclosures across YABS & NVMe checks.",
    },
    {
        "priority": "P2",
        "group": "G5, G6 & G7 · Roadmap",
        "title": "CNCF, OCP, Green Software SCI, Academic (SPEC/SIGMETRICS)",
        "status": "Reference adopted",
        "detail": "2027-H2 research roadmap: telemetry-backed energy/kWh and Kubernetes conformance only when vendor proof exists.",
    },
]


def build_standards_report(priority: Optional[str] = None) -> AuditReport:
    """Build a read-only CLI summary of ServerCostIndex SCI-STD-2027.1 groups."""
    selected = [
        g for g in STANDARDS_GROUPS if not priority or g["priority"].upper() == priority.upper()
    ]
    items: List[CheckItem] = []
    for entry in selected:
        items.append(
            CheckItem(
                label=f"[{entry['priority']}] {entry['group']}",
                status=STATUS_PASS if entry["priority"] == "P0" else STATUS_INFO,
                value=f"{entry['title']} ({entry['status']})",
                detail=entry["detail"],
            )
        )
    return AuditReport(
        title="servercostindex-online · Institutional Standards Registry (SCI-STD-2027.1)",
        subtitle="(8 groups · zero certification claimed)",
        host_summary=f"Showing {len(selected)}/{len(STANDARDS_GROUPS)} groups · Non-endorsement boundary active",
        items=items,
        verdict="Adopting open definitions & reproducible math establishes transparency, never third-party certification.",
        deep_link="https://servercostindex.online/en/standards-and-methodology/",
        deep_link_label="Inspect interactive 21-standard registry",
        next_commands=[
            ("sci vps --repeat 3", "Measure CPU steal & 4K IOPS median (SPEC RG-2019-03)"),
            ("sci tco vps --promo 4 --renewal 8 --vcpu 4 --ram 8", "Compute TCO24 + FinOps unit economics"),
            ("sci find \"8gb vps port 25\" --compare", "Compare top 5 verified offers under SCI-2027.1"),
        ],
        citation_keys=[
            "nist_800_145",
            "iso_22123_1",
            "finops_framework",
            "ietf_rfc5321",
            "ietf_rfc6409",
            "spec_rg_2019_03",
            "mlcommons",
            "ripe_stat",
        ],
        extra={"registry_version": "SCI-STD-2027.1", "groups_shown": len(selected)},
    )
