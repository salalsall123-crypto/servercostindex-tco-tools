"""Static, zero-telemetry provenance and engineering citation registry for servercostindex-online."""

from typing import Dict, List

SCI_STANDARD_META: Dict[str, object] = {
    "standard_id": "SCI-2027.1",
    "registry_id": "SCI-STD-2027.1",
    "standard_url": "https://servercostindex.online/en/research/comparison-standard-2027/",
    "methodology_url": "https://servercostindex.online/en/standards-and-methodology/",
    "corrections_url": "https://servercostindex.online/en/methodology/#corrections",
    "repository_url": "https://github.com/salalsall123-crypto/servercostindex-tco-tools",
    "doi": "10.5281/zenodo.25799183",
    "doi_url": "https://doi.org/10.5281/zenodo.25799183",
    "zenodo_record_url": "https://zenodo.org/records/25799183",
    "zero_telemetry": True,
    "non_endorsement_notice": (
        "Methodological reference only: adopting external standards establishes reproducible "
        "definitions and arithmetic, never third-party certification or endorsement."
    ),
}

AUTHORITATIVE_CITATIONS: Dict[str, Dict[str, str]] = {
    "nist_800_145": {
        "id": "NIST-SP-800-145",
        "institution": "NIST",
        "title": "NIST SP 800-145 (IaaS / Bare-Metal Model)",
        "url": "https://csrc.nist.gov/pubs/sp/800/145/final",
    },
    "iso_22123_1": {
        "id": "ISO-IEC-22123-1",
        "institution": "ISO/IEC",
        "title": "ISO/IEC 22123-1 Cloud Computing Vocabulary",
        "url": "https://www.iso.org/standard/82758.html",
    },
    "finops_framework": {
        "id": "FINOPS-UNIT-ECON",
        "institution": "FinOps Foundation",
        "title": "FinOps Cloud Unit Economics",
        "url": "https://www.finops.org/framework/",
    },
    "ietf_rfc5321": {
        "id": "IETF-RFC-5321",
        "institution": "IETF",
        "title": "RFC 5321 (Port 25 SMTP Relay)",
        "url": "https://www.rfc-editor.org/rfc/rfc5321.html",
    },
    "ietf_rfc6409": {
        "id": "IETF-RFC-6409",
        "institution": "IETF",
        "title": "RFC 6409 (Port 587 Submission)",
        "url": "https://www.rfc-editor.org/rfc/rfc6409.html",
    },
    "ripe_stat": {
        "id": "RIPE-ATLAS",
        "institution": "RIPE NCC",
        "title": "RIPE Atlas & RIPEstat BGP",
        "url": "https://www.ripe.net/analyse/internet-measurements/ripe-atlas/about-ripe-atlas/",
    },
    "spec_rg_2019_03": {
        "id": "SPEC-RG-2019-03",
        "institution": "SPEC RG",
        "title": "SPEC RG 2019 Reproducible Cloud Benchmarking",
        "url": "https://research.spec.org/fileadmin/user_upload/documents/rg_cloud/endorsed_publications/SPEC_RG_2019_Methodological_Principles_for_Reproducible_Performance_Evaluation_in_Cloud_Computing.pdf",
    },
    "mlcommons": {
        "id": "MLCOMMONS-MLPERF",
        "institution": "MLCommons",
        "title": "MLPerf Inference Disclosure Principles",
        "url": "https://mlcommons.org/benchmarks/",
    },
}


def resolve_citations(keys: List[str]) -> List[Dict[str, str]]:
    """Return deduplicated citation dicts for the requested keys."""
    seen = set()
    out: List[Dict[str, str]] = []
    for k in keys:
        if k in AUTHORITATIVE_CITATIONS and k not in seen:
            seen.add(k)
            out.append(dict(AUTHORITATIVE_CITATIONS[k]))
    return out
