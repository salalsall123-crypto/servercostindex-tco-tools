"""Spec-to-Server Price Finder (`sci find`) backed by strict 15/day, 5-offer API."""

import http.client
import json
import re
import socket
import ssl
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional

from .ui import AuditReport, CheckItem, STATUS_FAIL, STATUS_INFO, STATUS_PASS, STATUS_WARN


CLI_FIND_HOST = "servercostindex.online"
CLI_FIND_PATH = "/api/cli-find/"
CLI_FIND_ENDPOINT = f"https://{CLI_FIND_HOST}{CLI_FIND_PATH}"


def parse_natural_query(text: str) -> Dict[str, str]:
    """Deterministic, zero-RAM parser converting free-text server requests into API filters."""
    params: Dict[str, str] = {}
    low = text.lower()

    if any(w in low for w in ("gpu", "h100", "a100", "4090", "5090", "l40", "vram", "llm")):
        params["category"] = "gpu"
    elif any(w in low for w in ("dedicated", "bare metal", "bare-metal")):
        params["category"] = "dedicated"
    elif "cloud" in low:
        params["category"] = "cloud"
    else:
        params["category"] = "vps"

    # Match RAM: "4gb", "4 go", "32g ram", "16 gb"
    ram_m = re.search(r"\b(\d+(?:\.\d+)?)\s*(?:gb|go|g)\b(?:\s*(?:ram|mem|memory|vps|server))?", low)
    if ram_m:
        params["min_ram_gb"] = ram_m.group(1)

    # Match Traffic/Bandwidth: "20 tb"
    tb_m = re.search(r"\b(\d+(?:\.\d+)?)\s*tb\b", low)
    if tb_m:
        params["min_traffic_tb"] = tb_m.group(1)

    # Location keywords
    loc_map = {
        "germany": "DE",
        "deutschland": "DE",
        "frankfurt": "DE",
        "falkenstein": "DE",
        "nuremberg": "DE",
        "france": "FR",
        "paris": "FR",
        "finland": "FI",
        "helsinki": "FI",
        "netherlands": "NL",
        "amsterdam": "NL",
        "uk": "GB",
        "london": "GB",
        "usa": "US",
        "us": "US",
        "singapore": "SG",
        "japan": "JP",
        "tokyo": "JP",
        "canada": "CA",
    }
    for word, code in loc_map.items():
        if re.search(rf"\b{re.escape(word)}\b", low):
            params["location"] = code
            break

    if "kvm" in low:
        params["virtualization"] = "kvm"
    if "port 25" in low or "smtp" in low or "port25" in low:
        params["port_25"] = "open"
    if "ipv4" in low:
        params["ipv4"] = "true"
    if "no renewal" in low or "flat" in low:
        params["no_renewal_trap"] = "true"

    return params


def _resolve_via_doh(hostname: str, timeout: int = 6) -> Optional[str]:
    """Resolve hostname A record via DNS-over-HTTPS when local OS DNS fails."""
    for doh_url in (
        f"https://dns.google/resolve?name={urllib.parse.quote(hostname)}&type=A",
        f"https://cloudflare-dns.com/dns-query?name={urllib.parse.quote(hostname)}&type=A",
    ):
        try:
            req = urllib.request.Request(doh_url, headers={"Accept": "application/dns-json"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            for ans in data.get("Answer") or []:
                if ans.get("type") == 1 and ans.get("data"):
                    return str(ans["data"])
        except Exception:
            continue
    return None


def _https_get_with_sni(ip: str, hostname: str, path_qs: str, timeout: int = 12) -> Dict[str, Any]:
    """Connect directly to resolved IP while verifying TLS certificate for hostname via SNI."""
    ctx = ssl.create_default_context()
    raw_sock = socket.create_connection((ip, 443), timeout=timeout)
    tls_sock = ctx.wrap_socket(raw_sock, server_hostname=hostname)
    conn = http.client.HTTPSConnection(hostname, 443, timeout=timeout, context=ctx)
    conn.sock = tls_sock
    try:
        conn.request(
            "GET",
            path_qs,
            headers={
                "Host": hostname,
                "User-Agent": "servercostindex-online/0.2.1",
                "Accept": "application/json",
            },
        )
        resp = conn.getresponse()
        body = resp.read().decode("utf-8", errors="replace")
        if resp.status in (301, 302, 307, 308):
            loc = resp.getheader("Location")
            if loc and loc.startswith("/"):
                conn.close()
                return _https_get_with_sni(ip, hostname, loc, timeout=timeout)
        try:
            parsed = json.loads(body)
        except json.JSONDecodeError:
            parsed = {"error": f"HTTP {resp.status}: {body[:200]}"}
        if resp.status >= 400:
            parsed["_http_status"] = resp.status
        return parsed
    finally:
        conn.close()


def fetch_matching_offers(params: Dict[str, str], timeout: int = 12) -> Dict[str, Any]:
    qs = urllib.parse.urlencode(params)
    url = f"{CLI_FIND_ENDPOINT}?{qs}"
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": "servercostindex-online/0.2.1",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            err = json.loads(body)
        except json.JSONDecodeError:
            err = {"error": body[:200]}
        err["_http_status"] = exc.code
        return err
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, socket.gaierror) or "getaddrinfo" in str(exc).lower():
            ip = _resolve_via_doh(CLI_FIND_HOST)
            if ip:
                try:
                    return _https_get_with_sni(ip, CLI_FIND_HOST, f"{CLI_FIND_PATH}?{qs}", timeout=timeout)
                except Exception as sni_exc:
                    return {"error": f"Network error (DoH fallback): {sni_exc}", "_http_status": 0}
        return {"error": f"Network error: {exc}", "_http_status": 0}
    except Exception as exc:
        return {"error": f"Network error: {exc}", "_http_status": 0}


def build_find_report(
    query_text: Optional[str] = None,
    category: Optional[str] = None,
    min_ram_gb: Optional[float] = None,
    location: Optional[str] = None,
    port_25: bool = False,
    no_renewal_trap: bool = False,
    ipv4: bool = False,
    lang: str = "en",
) -> AuditReport:
    params: Dict[str, str] = {}
    if query_text:
        params.update(parse_natural_query(query_text))
    if category:
        params["category"] = category
    if min_ram_gb is not None:
        params["min_ram_gb"] = str(min_ram_gb)
    if location:
        params["location"] = location.upper()
    if port_25:
        params["port_25"] = "open"
    if no_renewal_trap:
        params["no_renewal_trap"] = "true"
    if ipv4:
        params["ipv4"] = "true"
    params["lang"] = lang

    data = fetch_matching_offers(params)
    if data.get("_http_status") == 429:
        retry = data.get("retry_after_seconds", 3600)
        return AuditReport(
            title="servercostindex-online · Spec-to-Server Price Finder",
            subtitle="(rate limited)",
            host_summary=query_text or str(params),
            items=[
                CheckItem(
                    label="Rate Limit (15/day)",
                    status=STATUS_FAIL,
                    value="Daily IP quota reached (15 requests/day)",
                    detail=f"Reset in ~{retry // 60} min. Browse unlimited filters on the web:",
                    fix="https://servercostindex.online/en/",
                )
            ],
            verdict="Daily CLI quota reached — use the web index for unlimited searches.",
            deep_link="https://servercostindex.online/en/",
            deep_link_label="Open Web Price Finder",
            extra=data,
        )

    if data.get("error"):
        return AuditReport(
            title="servercostindex-online · Spec-to-Server Price Finder",
            subtitle="(error)",
            host_summary=query_text or str(params),
            items=[CheckItem("Lookup Error", STATUS_WARN, str(data.get("error")))],
            verdict="Could not reach ServerCostIndex search API.",
            deep_link="https://servercostindex.online/en/",
            deep_link_label="Search directly on ServerCostIndex",
            extra=data,
        )

    offers: List[Dict[str, Any]] = data.get("offers") or []
    rl = data.get("rate_limit") or {}
    remaining = rl.get("remaining", "?")

    items: List[CheckItem] = []
    if not offers:
        items.append(
            CheckItem(
                label="No Exact Matches",
                status=STATUS_WARN,
                value="0 offers matched all filters",
                detail="Try relaxing --location or --ram, or search the full index on the web.",
                fix="https://servercostindex.online/en/",
            )
        )
    else:
        for idx, o in enumerate(offers[:5], start=1):
            cur = o.get("currency", "USD")
            renew = o.get("renewal_price")
            promo = o.get("promo_price") or renew or "?"
            renew_disp = renew or promo
            unit = "/hr" if o.get("billing_period") == "hourly" else "/mo"
            vcpu = o.get("vcpu") or "?"
            ram = o.get("ram_gb")
            ram_s = f"{ram} GB RAM" if ram else "? GB RAM"
            disk = o.get("storage_gb")
            disk_s = f"{disk} GB" if disk else "custom disk"
            p25 = o.get("port_25_policy", "unknown")
            verif = o.get("verification_status", "unverified")
            cliff_warn = str(renew_disp) != str(promo)
            status = STATUS_WARN if cliff_warn else STATUS_PASS
            items.append(
                CheckItem(
                    label=f"#{idx} {o.get('provider')} · {o.get('plan_name')}",
                    status=status,
                    value=f"{promo} {cur}{unit} (renew: {renew_disp} {cur}) · {vcpu} vCPU · {ram_s} · {disk_s}",
                    detail=f"Status: {verif} · Port 25: {p25} · IPv4: {'yes' if o.get('ipv4_included') else 'no'}",
                    fix=f"Fact-check & Order: {o.get('fact_check_url')}",
                )
            )

    items.append(
        CheckItem(
            label="API Quota",
            status=STATUS_INFO,
            value=f"{len(offers)}/5 offers shown · {remaining}/15 requests remaining today",
        )
    )

    return AuditReport(
        title="servercostindex-online · Spec-to-Server Price Finder",
        subtitle="(max 5 offers · 15 req/day)",
        host_summary=f"Query: {query_text}" if query_text else f"Filters: {params}",
        items=items,
        verdict=f"Returned {len(offers)} verified match(es). Click any Fact-Check URL above to view full benchmarks & Order.",
        deep_link="https://servercostindex.online/en/",
        deep_link_label="Full ServerCostIndex Comparison",
        extra=data,
    )
