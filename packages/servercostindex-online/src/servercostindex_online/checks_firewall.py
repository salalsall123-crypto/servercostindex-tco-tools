"""Read-only Docker-vs-UFW bypass & exposed local AI/DB port leak detector."""

import platform
import re
import subprocess
from typing import Dict, List, Tuple

from .ui import (
    AuditReport,
    CheckItem,
    STATUS_FAIL,
    STATUS_INFO,
    STATUS_PASS,
    STATUS_WARN,
    compute_grade,
)


SENSITIVE_PORTS: Dict[int, str] = {
    11434: "Ollama LLM API (unauthenticated by default)",
    8000: "vLLM / FastAPI / LLM endpoint",
    8080: "llama.cpp / OpenWebUI / Admin HTTP",
    7860: "Gradio / Stable Diffusion WebUI",
    5432: "PostgreSQL database",
    3306: "MySQL / MariaDB database",
    6379: "Redis cache/store (often no auth)",
    27017: "MongoDB database",
    9000: "Portainer / MinIO",
    9443: "Portainer HTTPS",
}


def _run(cmd: List[str], timeout: int = 4) -> Tuple[int, str]:
    try:
        p = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout,
            check=False,
        )
        return p.returncode, (p.stdout or p.stderr).strip()
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""


def parse_docker_public_ports(docker_ps_output: str) -> List[Dict[str, str]]:
    """Parse `docker ps --format '{{.Names}}|{{.Ports}}'` for 0.0.0.0 / ::: public binds."""
    exposed: List[Dict[str, str]] = []
    for line in docker_ps_output.splitlines():
        if "|" not in line:
            continue
        name, ports_str = line.split("|", 1)
        for token in ports_str.split(","):
            tok = token.strip()
            if "->" not in tok:
                continue
            host_side, cont_side = tok.split("->", 1)
            if host_side.startswith(("0.0.0.0:", ":::")):
                host_port = host_side.rsplit(":", 1)[-1]
                exposed.append(
                    {
                        "container": name.strip(),
                        "host_bind": host_side.strip(),
                        "host_port": host_port,
                        "container_port": cont_side.strip(),
                    }
                )
    return exposed


def parse_ss_public_ports(ss_output: str) -> List[Tuple[int, str]]:
    """Extract (port, process) bound to wildcard 0.0.0.0 or [::] / * from `ss -tulpn`."""
    results: List[Tuple[int, str]] = []
    seen = set()
    for line in ss_output.splitlines()[1:]:
        parts = line.split()
        if len(parts) < 5:
            continue
        local_addr = parts[4]
        if local_addr.startswith(("127.0.0.1:", "[::1]:", "::1:")):
            continue
        if not (local_addr.startswith(("0.0.0.0:", "*:", "[::]:", ":::"))):
            continue
        port_str = local_addr.rsplit(":", 1)[-1]
        if not port_str.isdigit():
            continue
        port = int(port_str)
        if port in seen:
            continue
        seen.add(port)
        proc = ""
        m = re.search(r'users:\(\("([^"]+)"', line)
        if m:
            proc = m.group(1)
        results.append((port, proc))
    return sorted(results)


def run_firewall_audit() -> AuditReport:
    items: List[CheckItem] = []
    score = 100

    # 1. UFW status
    rc_ufw, out_ufw = _run(["ufw", "status"])
    ufw_active = False
    if rc_ufw == 0 and "status: active" in out_ufw.lower():
        ufw_active = True
        items.append(CheckItem(label="UFW Firewall", status=STATUS_PASS, value="Active"))
    elif rc_ufw == 0:
        score -= 15
        items.append(
            CheckItem(
                label="UFW Firewall",
                status=STATUS_WARN,
                value="Inactive or unconfigured",
                fix="sudo ufw allow OpenSSH && sudo ufw enable",
            )
        )
    else:
        items.append(
            CheckItem(
                label="UFW Firewall",
                status=STATUS_INFO,
                value="ufw not installed or requires sudo",
            )
        )

    # 2. Docker 0.0.0.0 Bypass Check
    rc_doc, out_doc = _run(["docker", "ps", "--format", "{{.Names}}|{{.Ports}}"])
    if rc_doc == 0:
        exposed_containers = parse_docker_public_ports(out_doc)
        if exposed_containers:
            for c in exposed_containers[:6]:
                score -= 18 if ufw_active else 12
                port_num = int(c["host_port"]) if c["host_port"].isdigit() else 0
                note = SENSITIVE_PORTS.get(port_num, "Exposed directly via iptables, bypassing UFW")
                items.append(
                    CheckItem(
                        label=f"Docker: {c['container']}",
                        status=STATUS_FAIL,
                        value=f"{c['host_bind']} -> {c['container_port']} (BYPASSES UFW)",
                        detail=note,
                        fix=f"In docker-compose.yml use: ports: [\"127.0.0.1:{c['host_port']}:{c['container_port'].split('/')[0]}\"]",
                    )
                )
        else:
            items.append(
                CheckItem(
                    label="Docker Port Bindings",
                    status=STATUS_PASS,
                    value="No 0.0.0.0 Docker port exposures found",
                )
            )
    else:
        items.append(
            CheckItem(
                label="Docker Port Bindings",
                status=STATUS_INFO,
                value="Docker not running or permission denied",
            )
        )

    # 3. Exposed Local LLM / DB Wildcard Sockets
    rc_ss, out_ss = _run(["ss", "-tulpn"])
    if rc_ss == 0 and out_ss:
        pub_ports = parse_ss_public_ports(out_ss)
        sensitive_hits = [(p, proc) for p, proc in pub_ports if p in SENSITIVE_PORTS]
        if sensitive_hits:
            for port, proc in sensitive_hits[:5]:
                score -= 15
                proc_label = f" ({proc})" if proc else ""
                items.append(
                    CheckItem(
                        label=f"Port {port}{proc_label}",
                        status=STATUS_FAIL,
                        value=f"Listening on 0.0.0.0:{port}",
                        detail=SENSITIVE_PORTS[port],
                        fix=f"Bind service to 127.0.0.1:{port} and front with Caddy/Nginx + auth.",
                    )
                )
        else:
            items.append(
                CheckItem(
                    label="Sensitive AI/DB Ports",
                    status=STATUS_PASS,
                    value=f"{len(pub_ports)} wildcard port(s) — no exposed DB/LLM APIs detected",
                )
            )

    score = max(0, min(100, score))
    grade = compute_grade(score)
    verdict = (
        "No silent Docker-UFW bypasses or exposed DB/LLM ports detected."
        if score >= 85
        else "Public port exposures detected — bind internal services to 127.0.0.1."
    )

    return AuditReport(
        title="servercostindex-online · Firewall & Port Leak Audit",
        subtitle="(read-only)",
        host_summary=f"{platform.system()} {platform.release()} · {platform.machine()}",
        items=items,
        score=score,
        grade=grade,
        verdict=verdict,
        deep_link="https://servercostindex.online/en/",
        deep_link_label="ServerCostIndex Guides & Index",
    )
