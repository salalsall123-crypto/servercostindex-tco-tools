"""Spec-to-Server Price Finder (`sci find`) backed by strict 15/day, 5-offer API."""

import http.client
import json
import os
import re
import shutil
import socket
import ssl
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

from .ui import (
    AuditReport,
    CheckItem,
    STATUS_FAIL,
    STATUS_INFO,
    STATUS_PASS,
    STATUS_WARN,
    TableColumn,
    TableData,
    Theme,
    truncate_plain,
)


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
                "User-Agent": f"servercostindex-online/{__import__('servercostindex_online').__version__}",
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
            "User-Agent": f"servercostindex-online/{__import__('servercostindex_online').__version__}",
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


def _cache_path() -> str:
    return os.path.join(tempfile.gettempdir(), "sci_find_cache.json")


def _load_cached_response(cache_key: str, ttl_sec: int = 900) -> Optional[Dict[str, Any]]:
    try:
        with open(_cache_path(), "r", encoding="utf-8") as fh:
            store = json.load(fh)
        entry = store.get(cache_key)
        if entry and (time.time() - float(entry.get("ts", 0))) < ttl_sec:
            data = dict(entry["data"])
            data["_cached"] = True
            return data
    except Exception:
        pass
    return None


def _save_cached_response(cache_key: str, data: Dict[str, Any]) -> None:
    try:
        store: Dict[str, Any] = {}
        try:
            with open(_cache_path(), "r", encoding="utf-8") as fh:
                store = json.load(fh)
        except Exception:
            store = {}
        now = time.time()
        store = {k: v for k, v in store.items() if (now - float(v.get("ts", 0))) < 900}
        store[cache_key] = {"ts": now, "data": data}
        with open(_cache_path(), "w", encoding="utf-8") as fh:
            json.dump(store, fh)
    except Exception:
        pass


def _fmt_price(val: Any, currency: str, period: str) -> str:
    if val is None or val == "?":
        return "?"
    sym_map = {"USD": "$", "EUR": "€", "GBP": "£"}
    sym = sym_map.get(currency.upper(), f"{currency} ")
    unit = "/hr" if period == "hourly" else "/mo"
    try:
        num = float(val)
        if num >= 1000:
            s = f"{num:.0f}"
        elif num >= 1:
            s = f"{num:.2f}"
        else:
            s = f"{num:.4f}".rstrip("0").rstrip(".")
        return f"{sym}{s}{unit}"
    except Exception:
        return f"{sym}{val}{unit}"


def _to_float(val: Any, default: float = 1e12) -> float:
    try:
        return float(val)
    except Exception:
        return default


def _build_find_table(offers: List[Dict[str, Any]], theme: Theme) -> TableData:
    term_w = max(80, min(100, shutil.get_terminal_size((96, 24)).columns))
    compact = term_w < 90
    plan_w = max(16, term_w - (64 if compact else 69))
    price_w = 8 if compact else 9
    specs_w = 11 if compact else 14
    sep = " - " if theme.ascii else " · "

    columns = [
        TableColumn("#", 2, "right"),
        TableColumn("Provider / Plan", plan_w, "left"),
        TableColumn("Price", price_w, "right"),
        TableColumn("Renew", price_w, "right"),
        TableColumn("Specs", specs_w, "left"),
        TableColumn("Port 25", 7, "center"),
        TableColumn("IPv4", 4, "center"),
    ]

    rows: List[List[str]] = []
    footnotes: List[Tuple[str, str]] = []
    p25_labels = {
        "open": ("Open", theme.ok),
        "open_default": ("Open", theme.ok),
        "self_service_unblock": ("Toggle", theme.ok),
        "self_service_toggle": ("Toggle", theme.ok),
        "ticket_unblock": ("Ticket", theme.warn),
        "kyc": ("KYC", theme.warn),
        "kyc_required": ("KYC", theme.warn),
        "blocked": ("Blocked", theme.fail),
    }

    for idx, o in enumerate(offers[:5], start=1):
        cur = str(o.get("currency") or "USD")
        period = str(o.get("billing_period") or "monthly")
        promo = o.get("promo_price") or o.get("renewal_price")
        renew = o.get("renewal_price") or promo
        price_s = _fmt_price(promo, cur, period)
        renew_s = _fmt_price(renew, cur, period)
        cliff = str(renew) != str(promo)

        prov_plan_plain = truncate_plain(f"{o.get('provider', '')}{sep}{o.get('plan_name', '')}", plan_w, theme.ascii)
        vcpu_raw = o.get("vcpu")
        if isinstance(vcpu_raw, (int, float)) and float(vcpu_raw).is_integer():
            vcpu = str(int(vcpu_raw))
        else:
            vcpu = str(vcpu_raw or "?")
        ram = o.get("ram_gb")
        disk = o.get("storage_gb")
        ram_s = f"{int(ram) if isinstance(ram, (int, float)) and float(ram).is_integer() else ram}G" if ram else "?G"
        disk_s = f"{int(disk) if isinstance(disk, (int, float)) and float(disk).is_integer() else disk}G" if disk else "-"
        specs_raw = f"{vcpu}v/{ram_s}/{disk_s}" if compact else f"{vcpu}c / {ram_s} / {disk_s}"
        specs_plain = truncate_plain(specs_raw, specs_w, theme.ascii)

        p25_key = str(o.get("port_25_policy", "unknown")).lower()
        p25_text, p25_fn = p25_labels.get(p25_key, ("Unknown", theme.muted))
        ipv4_yes = bool(o.get("ipv4_included"))

        rows.append([
            theme.brand(str(idx)),
            theme.bold(prov_plan_plain),
            theme.bold(truncate_plain(price_s, price_w, theme.ascii)),
            (theme.warn if cliff else theme.ok)(truncate_plain(renew_s, price_w, theme.ascii)),
            theme.muted(specs_plain),
            p25_fn(p25_text),
            theme.ok("Yes") if ipv4_yes else theme.warn("No"),
        ])
        footnotes.append((f"{theme.brand(f'[{idx}]')} {truncate_plain(prov_plan_plain, 24, theme.ascii)}", str(o.get("fact_check_url", ""))))

    return TableData(columns=columns, rows=rows, footnotes=footnotes)


def _fmt_compare_spec(o: Dict[str, Any]) -> str:
    vcpu_raw = o.get("vcpu")
    ram = o.get("ram_gb")
    disk = o.get("storage_gb")
    vcpu_s = (
        f"{int(vcpu_raw)}c"
        if isinstance(vcpu_raw, (int, float)) and float(vcpu_raw) > 0 and float(vcpu_raw).is_integer()
        else (f"{vcpu_raw}c" if isinstance(vcpu_raw, (int, float)) and float(vcpu_raw) > 0 else "Not disclosed")
    )
    ram_s = (
        f"{int(ram) if float(ram).is_integer() else ram}GB"
        if isinstance(ram, (int, float)) and float(ram) > 0
        else "Not disclosed"
    )
    disk_s = (
        f"{int(disk) if float(disk).is_integer() else disk}GB"
        if isinstance(disk, (int, float)) and float(disk) > 0
        else "Not disclosed"
    )
    if vcpu_s == "Not disclosed" and ram_s == "Not disclosed" and disk_s == "Not disclosed":
        return "Not disclosed"
    return f"{vcpu_s} / {ram_s} / {disk_s}"


def _calc_24m_tco_display(o: Dict[str, Any]) -> Tuple[str, str]:
    cur = str(o.get("currency") or "USD").upper()
    period = str(o.get("billing_period") or "monthly").lower()
    promo = o.get("promo_price") if o.get("promo_price") is not None else o.get("renewal_price")
    renew = o.get("renewal_price") if o.get("renewal_price") is not None else promo
    p_val = _to_float(promo, -1.0)
    r_val = _to_float(renew, p_val)
    if p_val <= 0:
        return "Not disclosed", "Price not disclosed"
    sym = {"USD": "$", "EUR": "€", "GBP": "£"}.get(cur, f"{cur} ")
    if period == "hourly":
        total = p_val * 730.0 * 24.0
        return f"{sym}{total:,.0f} {cur}", f"730h x 24m x {sym}{p_val:.4g}/hr = {sym}{total:,.2f} {cur}"
    total = 12.0 * p_val + 12.0 * r_val
    return f"{sym}{total:,.2f} {cur}", f"12 x {sym}{p_val:.2f} + 12 x {sym}{r_val:.2f} = {sym}{total:,.2f} {cur}"


def _build_compare_table(offers: List[Dict[str, Any]], theme: Theme) -> TableData:
    term_w = max(86, min(116, shutil.get_terminal_size((104, 24)).columns))
    plan_w = max(16, term_w - 86)
    sep = " - " if theme.ascii else " · "
    columns = [
        TableColumn("#", 2, "right"),
        TableColumn("Provider / Plan", plan_w, "left"),
        TableColumn("Promo -> Renew", 19, "right"),
        TableColumn("24m TCO (Native)", 16, "right"),
        TableColumn("Specs (vCPU/RAM/Disk)", 21, "left"),
        TableColumn("Port 25", 11, "center"),
        TableColumn("Verified", 10, "center"),
    ]
    p25_map = {
        "open": ("Open", theme.ok),
        "open_default": ("Open", theme.ok),
        "self_service_unblock": ("Toggle", theme.ok),
        "self_service_toggle": ("Toggle", theme.ok),
        "ticket_unblock": ("Ticket", theme.warn),
        "kyc": ("KYC", theme.warn),
        "kyc_required": ("KYC", theme.warn),
        "blocked": ("Blocked", theme.fail),
    }
    rows: List[List[str]] = []
    footnotes: List[Tuple[str, str]] = []
    for idx, o in enumerate(offers[:5], start=1):
        cur = str(o.get("currency") or "USD").upper()
        period = str(o.get("billing_period") or "monthly").lower()
        promo = o.get("promo_price") if o.get("promo_price") is not None else o.get("renewal_price")
        renew = o.get("renewal_price") if o.get("renewal_price") is not None else promo
        promo_s = _fmt_price(promo, cur, period) if _to_float(promo, -1.0) > 0 else "Not disclosed"
        renew_s = _fmt_price(renew, cur, period) if _to_float(renew, -1.0) > 0 else "Not disclosed"
        arrow = " -> " if theme.ascii else " → "
        pr_str = promo_s if promo_s == renew_s else f"{promo_s}{arrow}{renew_s}"
        cliff = promo_s != renew_s and promo_s != "Not disclosed"
        tco_s, _ = _calc_24m_tco_display(o)
        spec_s = truncate_plain(_fmt_compare_spec(o), 21, theme.ascii)
        p25_key = str(o.get("port_25_policy") or "unknown").lower()
        p25_text, p25_fn = p25_map.get(p25_key, ("Not disclosed", theme.muted))
        ver_raw = str(o.get("last_verified_at") or "")[:10]
        ver_s = ver_raw if len(ver_raw) == 10 else "Not disclosed"
        prov_plan = truncate_plain(f"{o.get('provider', '')}{sep}{o.get('plan_name', '')}", plan_w, theme.ascii)
        rows.append([
            theme.brand(str(idx)),
            theme.bold(prov_plan),
            (theme.warn if cliff else theme.ok)(truncate_plain(pr_str, 19, theme.ascii)),
            theme.bold(truncate_plain(tco_s, 16, theme.ascii)),
            theme.muted(spec_s),
            p25_fn(p25_text),
            theme.muted(ver_s),
        ])
        footnotes.append((f"{theme.brand(f'[{idx}]')} {truncate_plain(prov_plan, 24, theme.ascii)}", str(o.get("fact_check_url", ""))))
    return TableData(columns=columns, rows=rows, footnotes=footnotes)


def build_find_report(
    query_text: Optional[str] = None,
    category: Optional[str] = None,
    min_ram_gb: Optional[float] = None,
    location: Optional[str] = None,
    port_25: bool = False,
    no_renewal_trap: bool = False,
    ipv4: bool = False,
    lang: str = "en",
    sort_by: Optional[str] = None,
    no_cache: bool = False,
    compare: bool = False,
    theme: Optional[Theme] = None,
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

    cache_key = urllib.parse.urlencode(sorted(params.items()))
    data = None if no_cache else _load_cached_response(cache_key)
    if data is None:
        data = fetch_matching_offers(params)
        if not data.get("error") and data.get("_http_status", 200) == 200:
            _save_cached_response(cache_key, data)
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

    offers: List[Dict[str, Any]] = list(data.get("offers") or [])
    if sort_by == "price":
        offers.sort(key=lambda o: _to_float(o.get("promo_price") or o.get("renewal_price")))
    elif sort_by == "ram":
        offers.sort(key=lambda o: -_to_float(o.get("ram_gb"), 0.0))
    elif sort_by == "disk":
        offers.sort(key=lambda o: -_to_float(o.get("storage_gb"), 0.0))
    elif sort_by == "vcpu":
        offers.sort(key=lambda o: -_to_float(o.get("vcpu"), 0.0))

    rl = data.get("rate_limit") or {}
    remaining = rl.get("remaining", "?")
    cached_note = " · cached (0 quota used)" if data.get("_cached") else ""
    active_theme = theme or Theme()

    items: List[CheckItem] = []
    insights: List[str] = []
    next_commands: List[Tuple[str, str]] = []
    table: Optional[TableData] = None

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
        next_commands = [
            ("sci find \"cheap 4 go vps\"", "Try a broader 4GB VPS query"),
            ("sci find --category gpu --ram 16", "Compare cloud GPU hourly rates"),
            ("sci audit --quick", "Benchmark your current server"),
        ]
    else:
        table = _build_compare_table(offers, active_theme) if compare else _build_find_table(offers, active_theme)
        traps = [o for o in offers[:5] if str(o.get("renewal_price") or o.get("promo_price")) != str(o.get("promo_price") or o.get("renewal_price"))]
        first = offers[0]
        f_cur = str(first.get("currency") or "USD")
        f_period = str(first.get("billing_period") or "monthly")
        f_promo = _to_float(first.get("promo_price") or first.get("renewal_price"), 0.0)
        f_renew = _to_float(first.get("renewal_price") or f_promo, f_promo)
        f_ram = _to_float(first.get("ram_gb"), 0.0)
        per_gb = f" ({_fmt_price(round(f_promo / f_ram, 2), f_cur, f_period).replace('/mo','').replace('/hr','')}/GB)" if f_ram > 0 and f_promo > 0 else ""

        if compare:
            top_n = offers[:5]
            p25_doc = sum(1 for o in top_n if str(o.get("port_25_policy") or "unknown").lower() not in ("unknown", "", "none"))
            p25_undoc = len(top_n) - p25_doc
            _, tco_formula = _calc_24m_tco_display(first)
            insights.append(f"24m TCO Formula (#1 {first.get('provider')}): {tco_formula} (excl. VAT/addons)")
            insights.append(
                f"Documented Denominator: Port 25 disclosed on {p25_doc}/{len(top_n)} plans ({p25_undoc} undisclosed, not treated as blocked); "
                f"renewal changes on {len(traps)}/{len(top_n)}"
            )
            if len(top_n) >= 2:
                second = top_n[1]
                s_cur = str(second.get("currency") or "USD")
                s_period = str(second.get("billing_period") or "monthly")
                s_promo = _to_float(second.get("promo_price") or second.get("renewal_price"), 0.0)
                insights.append(
                    f"Workload Fit: Choose #{1} ({first.get('provider')} {_fmt_price(f_promo, f_cur, f_period)}) for lower entry cost; "
                    f"choose #{2} ({second.get('provider')} {_fmt_price(s_promo, s_cur, s_period)}) if its spec/region/Port 25 policy fits better"
                )
            else:
                insights.append("Scope Note: Prices reflect documented base plans only; verify VAT, extra IPv4, and backup fees on the fact-check URL.")
        else:
            insights.append(f"Top Pick: {first.get('provider')} {first.get('plan_name')} at {_fmt_price(f_promo, f_cur, f_period)}{per_gb}")
            if traps:
                insights.append(f"Renewal Alert: {len(traps)}/{len(offers[:5])} offer(s) change price at renewal — add --no-renewal-trap")
            else:
                insights.append(f"0% Hike Verified: All {len(offers[:5])} offers lock Year-1 pricing")
            if f_promo > 0:
                if f_period == "hourly":
                    insights.append(f"24m Continuous (#1): ~{round(f_promo * 730 * 24):,} {f_cur} ({_fmt_price(f_promo, f_cur, f_period)})")
                else:
                    tco_24 = 12 * f_promo + 12 * f_renew
                    insights.append(f"24m TCO (#1): {tco_24:.2f} {f_cur} ({tco_24 / 24:.2f}/mo effective)")

        q_disp = f'"{query_text}"' if query_text else '"4gb vps"'
        if not compare:
            next_commands.append((f"sci find {q_disp} --compare", "Side-by-side 24m TCO, Port 25 & workload matrix"))
        if not no_renewal_trap and traps:
            next_commands.append((f"sci find {q_disp} --no-renewal-trap", "Exclude Year-2 renewal price hikes"))
        elif params.get("category") != "gpu":
            next_commands.append(("sci find --category gpu --ram 24", "Compare 24GB cloud GPU hourly rates"))
        else:
            next_commands.append((f"sci find {q_disp} --ipv4", "Require included dedicated IPv4"))

        if f_period == "hourly" and f_promo > 0:
            next_commands.append((f"sci tco llm --hourly {f_promo} --tps 65", "Estimate self-hosted $/1M token cost"))
        elif f_promo > 0:
            next_commands.append((f"sci tco vps --promo {f_promo} --renewal {f_renew}", "Model 24-month TCO for #1 pick"))
        if compare:
            next_commands.append(("sci audit --quick", "Benchmark your current server against these specs"))

        for idx, o in enumerate(offers[:5], start=1):
            cur = o.get("currency", "USD")
            renew = o.get("renewal_price")
            promo = o.get("promo_price") or renew or "?"
            renew_disp = renew or promo
            unit = "/hr" if o.get("billing_period") == "hourly" else "/mo"
            vcpu_raw = o.get("vcpu")
            if isinstance(vcpu_raw, (int, float)) and float(vcpu_raw) > 0 and float(vcpu_raw).is_integer():
                vcpu = str(int(vcpu_raw))
            elif isinstance(vcpu_raw, (int, float)) and float(vcpu_raw) > 0:
                vcpu = str(vcpu_raw)
            else:
                vcpu = "Not disclosed"
            ram = o.get("ram_gb")
            ram_s = f"{ram} GB RAM" if isinstance(ram, (int, float)) and float(ram) > 0 else "RAM not disclosed"
            disk = o.get("storage_gb")
            disk_s = f"{disk} GB" if isinstance(disk, (int, float)) and float(disk) > 0 else "Disk not disclosed"
            p25_raw = str(o.get("port_25_policy") or "unknown").lower()
            p25 = "Not disclosed" if p25_raw in ("unknown", "", "none") else p25_raw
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
            value=f"{len(offers)}/5 offers shown · {remaining}/15 requests remaining today{cached_note}",
        )
    )

    return AuditReport(
        title="servercostindex-online · Spec-to-Server Price Finder",
        subtitle="(max 5 offers · 15 req/day)",
        summary_label="Query" if query_text else "Filters",
        host_summary=query_text if query_text else str(params),
        items=items,
        insights=insights,
        next_commands=next_commands,
        table=table,
        verdict=f"Returned {len(offers)} verified match(es) · Quota: {remaining}/15 remaining today{cached_note}.",
        deep_link="https://servercostindex.online/en/research/comparison-standard-2027/" if compare else "https://servercostindex.online/en/",
        deep_link_label="Comparison Standard SCI-2027.1" if compare else "Full ServerCostIndex Comparison",
        citation_keys=["finops_framework", "nist_800_145", "ietf_rfc5321", "ietf_rfc6409", "ripe_stat"],
        extra=data,
    )
