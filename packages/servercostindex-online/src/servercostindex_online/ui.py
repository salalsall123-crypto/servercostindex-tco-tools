"""Zero-dependency terminal UI, color theme, scorecard, and Markdown/JSON renderer."""

from dataclasses import dataclass, field
import json
import os
import re
import sys
from typing import List, Optional, Dict, Any, Tuple

from .citations import SCI_STANDARD_META, resolve_citations


STATUS_PASS = "pass"
STATUS_WARN = "warn"
STATUS_FAIL = "fail"
STATUS_INFO = "info"


@dataclass
class CheckItem:
    label: str
    status: str  # pass | warn | fail | info
    value: str
    detail: str = ""
    fix: str = ""


@dataclass
class AuditReport:
    title: str
    subtitle: str
    host_summary: str
    items: List[CheckItem] = field(default_factory=list)
    score: Optional[int] = None
    grade: Optional[str] = None
    verdict: str = ""
    deep_link: str = "https://servercostindex.online"
    deep_link_label: str = "Compare live baselines"
    extra: Dict[str, Any] = field(default_factory=dict)
    summary_label: str = "Host"
    insights: List[str] = field(default_factory=list)
    next_commands: List[Tuple[str, str]] = field(default_factory=list)
    table: Optional["TableData"] = None
    citation_keys: List[str] = field(default_factory=list)

    def has_critical(self) -> bool:
        return any(item.status == STATUS_FAIL for item in self.items)

    def counts(self) -> Dict[str, int]:
        counts = {STATUS_PASS: 0, STATUS_WARN: 0, STATUS_FAIL: 0, STATUS_INFO: 0}
        for item in self.items:
            counts[item.status] = counts.get(item.status, 0) + 1
        return counts


class Theme:
    """Adaptive ANSI 256/16-color theme with graceful NO_COLOR and ASCII fallback."""

    def __init__(self, no_color: bool = False, ascii_only: bool = False) -> None:
        env_no_color = os.environ.get("NO_COLOR", "") != ""
        env_force = os.environ.get("FORCE_COLOR", "") != ""
        is_tty = sys.stdout.isatty()
        dumb = os.environ.get("TERM", "").lower() == "dumb"

        self.color = (not no_color and not env_no_color and not dumb) and (is_tty or env_force)
        self.ascii = ascii_only

        term = os.environ.get("TERM", "")
        colorterm = os.environ.get("COLORTERM", "")
        self.use_256 = self.color and ("256color" in term or "truecolor" in colorterm or "24bit" in colorterm)

    def _wrap(self, code_256: str, code_16: str, text: str) -> str:
        if not self.color:
            return text
        code = code_256 if self.use_256 else code_16
        return f"\033[{code}m{text}\033[0m"

    def brand(self, text: str) -> str:
        return self._wrap("1;38;5;39", "1;36", text)

    def bold(self, text: str) -> str:
        return self._wrap("1;97", "1;37", text)

    def header(self, text: str) -> str:
        return self._wrap("1;38;5;15", "1;37", text)

    def muted(self, text: str) -> str:
        return self._wrap("38;5;245", "90", text)

    def border(self, text: str) -> str:
        return self._wrap("38;5;240", "90", text)

    def ok(self, text: str) -> str:
        return self._wrap("1;38;5;42", "1;32", text)

    def warn(self, text: str) -> str:
        return self._wrap("1;38;5;214", "1;33", text)

    def fail(self, text: str) -> str:
        return self._wrap("1;38;5;203", "1;31", text)

    def info(self, text: str) -> str:
        return self._wrap("1;38;5;75", "1;34", text)

    def fix_cmd(self, text: str) -> str:
        return self._wrap("38;5;117", "36", text)

    def status_badge(self, status: str) -> str:
        if self.ascii:
            mapping = {
                STATUS_PASS: self.ok("[OK]  "),
                STATUS_WARN: self.warn("[WARN]"),
                STATUS_FAIL: self.fail("[FAIL]"),
                STATUS_INFO: self.info("[INFO]"),
            }
        else:
            mapping = {
                STATUS_PASS: self.ok("[✓]"),
                STATUS_WARN: self.warn("[!]"),
                STATUS_FAIL: self.fail("[✗]"),
                STATUS_INFO: self.info("[i]"),
            }
        return mapping.get(status, self.muted("[·]"))

    def health_bar(self, score: int, width: int = 16) -> str:
        clamped = max(0, min(100, score))
        filled = round((clamped / 100.0) * width)
        empty = width - filled
        ch_fill = "#" if self.ascii else "█"
        ch_empty = "-" if self.ascii else "░"
        bar = ch_fill * filled + ch_empty * empty
        if clamped >= 80:
            return self.ok(bar)
        if clamped >= 55:
            return self.warn(bar)
        return self.fail(bar)

    def grade_badge(self, grade: str) -> str:
        g = grade.upper()
        if g in ("A", "A+"):
            return self.ok(f" Grade {g} ")
        if g in ("B", "C"):
            return self.warn(f" Grade {g} ")
        return self.fail(f" Grade {g} ")


_IPV4_RE = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
_IPV6_RE = re.compile(r"\b(?:[0-9a-fA-F]{1,4}:){2,7}[0-9a-fA-F]{1,4}\b")


def redact_sensitive(text: str) -> str:
    """Anonymize public IPs while keeping loopback/private CIDRs readable."""
    def _mask_v4(match: re.Match) -> str:
        ip = match.group(0)
        if ip.startswith(("127.", "10.", "192.168.", "0.0.0.0")):
            return ip
        parts = ip.split(".")
        if parts[0] == "172" and parts[1].isdigit() and 16 <= int(parts[1]) <= 31:
            return ip
        return f"{parts[0]}.{parts[1]}.x.x"

    text = _IPV4_RE.sub(_mask_v4, text)
    text = _IPV6_RE.sub("xxxx:xxxx::/64", text)
    return text


def compute_grade(score: int) -> str:
    if score >= 90:
        return "A"
    if score >= 78:
        return "B"
    if score >= 62:
        return "C"
    if score >= 45:
        return "D"
    return "F"


_ANSI_RE = re.compile(r"\033\[[0-9;]*m")


def visible_len(text: str) -> int:
    """Return printable character width excluding ANSI SGR escape sequences."""
    return len(_ANSI_RE.sub("", text))


def truncate_plain(text: str, max_width: int, ascii_only: bool = False) -> str:
    """Truncate plain (uncolored) text cleanly with '…' (or '...' if ascii_only)."""
    if len(text) <= max_width:
        return text
    ell = "..." if ascii_only else "…"
    if max_width <= len(ell):
        return text[:max_width]
    return text[: max_width - len(ell)].rstrip() + ell


def pad_cell(text: str, width: int, align: str = "left") -> str:
    """Pad an ANSI-styled or plain string to exact visible width."""
    pad = max(0, width - visible_len(text))
    if align == "right":
        return (" " * pad) + text
    if align == "center":
        left = pad // 2
        return (" " * left) + text + (" " * (pad - left))
    return text + (" " * pad)


@dataclass
class TableColumn:
    header: str
    width: int
    align: str = "left"


@dataclass
class TableData:
    columns: List[TableColumn]
    rows: List[List[str]]
    footnotes: List[Tuple[str, str]] = field(default_factory=list)
    footnotes_title: str = "Fact-Check & Benchmark URLs"


def render_table(table: TableData, theme: Theme, indent: str = "  ") -> str:
    """Render a rounded Unicode (or --ascii) box-drawing table + optional URL block."""
    if theme.ascii:
        tl, tm, tr = "+", "+", "+"
        ml, mm, mr = "+", "+", "+"
        bl, bm, br = "+", "+", "+"
        hz, vt = "-", "|"
    else:
        tl, tm, tr = "╭", "┬", "╮"
        ml, mm, mr = "├", "┼", "┤"
        bl, bm, br = "╰", "┴", "╯"
        hz, vt = "─", "│"

    segs = [hz * (col.width + 2) for col in table.columns]
    top_border = theme.border(f"{indent}{tl}{tm.join(segs)}{tr}")
    mid_border = theme.border(f"{indent}{ml}{mm.join(segs)}{mr}")
    bot_border = theme.border(f"{indent}{bl}{bm.join(segs)}{br}")
    pipe = theme.border(vt)

    out: List[str] = [top_border]
    hdr_cells = [
        f" {theme.header(pad_cell(truncate_plain(c.header, c.width, theme.ascii), c.width, c.align))} "
        for c in table.columns
    ]
    out.append(f"{indent}{pipe}{pipe.join(hdr_cells)}{pipe}")
    out.append(mid_border)

    for row in table.rows:
        cells = []
        for idx, col in enumerate(table.columns):
            raw = row[idx] if idx < len(row) else ""
            cells.append(f" {pad_cell(raw, col.width, col.align)} ")
        out.append(f"{indent}{pipe}{pipe.join(cells)}{pipe}")

    out.append(bot_border)

    if table.footnotes:
        out.append("")
        out.append(f"{indent}{theme.bold(table.footnotes_title)}")
        max_lbl = max((visible_len(lbl) for lbl, _ in table.footnotes), default=12)
        for lbl, url in table.footnotes:
            out.append(f"{indent}{pad_cell(lbl, max_lbl + 2, 'left')}{theme.fix_cmd(url)}")

    return "\n".join(out)


def render_terminal(report: AuditReport, theme: Theme) -> str:
    lines: List[str] = []
    width = 68

    if theme.ascii:
        hz = "-"
        bullet = ">"
    else:
        hz = "─"
        bullet = "▸"

    rule = theme.border(f"  {hz * (width - 2)}")
    title_line = f"  {theme.brand(report.title)}  {theme.muted(report.subtitle)}"
    lines.append("")
    lines.append(rule)
    lines.append(title_line)
    lines.append(rule)

    if report.host_summary:
        lines.append(f"  {theme.muted(report.summary_label + ':')} {theme.bold(report.host_summary)}")

    if report.insights:
        lines.append("")
        for ins in report.insights:
            lines.append(f"  {theme.info(bullet)} {ins}")

    lines.append("")

    if report.table is not None:
        lines.append(render_table(report.table, theme))
    else:
        max_label = max((len(item.label) for item in report.items), default=14)
        label_col = max(16, min(22, max_label + 2))

        for item in report.items:
            badge = theme.status_badge(item.status)
            lbl = theme.bold(item.label.ljust(label_col))
            val = item.value
            if item.status == STATUS_FAIL:
                val = theme.fail(val)
            elif item.status == STATUS_WARN:
                val = theme.warn(val)
            elif item.status == STATUS_PASS:
                val = theme.ok(val)
            lines.append(f"  {badge} {lbl} {val}")
            if item.detail:
                lines.append(f"      {' ' * label_col} {theme.muted(item.detail)}")
            if item.fix:
                lines.append(f"      {' ' * label_col} {theme.muted('Fix:')} {theme.fix_cmd(item.fix)}")

    lines.append("")
    lines.append(f"  {theme.border(hz * (width - 2))}")

    counts = report.counts()
    summary_parts = []
    if counts[STATUS_FAIL]:
        summary_parts.append(theme.fail(f"{counts[STATUS_FAIL]} critical"))
    if counts[STATUS_WARN]:
        summary_parts.append(theme.warn(f"{counts[STATUS_WARN]} warnings"))
    if counts[STATUS_PASS]:
        summary_parts.append(theme.ok(f"{counts[STATUS_PASS]} passed"))

    if report.score is not None:
        grade = report.grade or compute_grade(report.score)
        bar = theme.health_bar(report.score)
        lines.append(
            f"  {theme.bold('Score:')} {bar} {theme.bold(f'{report.score}/100')} "
            f"{theme.grade_badge(grade)}  {theme.muted('·')}  {', '.join(summary_parts)}"
        )
    elif summary_parts:
        lines.append(f"  {theme.bold('Summary:')} {', '.join(summary_parts)}")

    if report.verdict:
        lines.append(f"  {theme.bold('Verdict:')} {report.verdict}")

    lines.append(f"  {theme.muted(report.deep_link_label + ':')} {theme.brand(report.deep_link)}")
    lines.append(
        f"  {theme.muted('Standard:')} {SCI_STANDARD_META['standard_url']} ({SCI_STANDARD_META['standard_id']})"
    )
    lines.append(
        f"  {theme.muted('Registry:')} {SCI_STANDARD_META['methodology_url']} · Repo: salalsall123-crypto/servercostindex-tco-tools · DOI: {SCI_STANDARD_META['doi']}"
    )
    if report.next_commands:
        lines.append("")
        lines.append(f"  {theme.bold('Explore Next:')}")
        for idx, (cmd, reason) in enumerate(report.next_commands, 1):
            lines.append(f"    {theme.muted(f'{idx}.')} {theme.fix_cmd(cmd)}  {theme.muted(f'# {reason}')}")
    lines.append(theme.muted("  Tip: Append --md for an anonymized Reddit/GitHub table, or --json for scripts."))
    lines.append("")
    return "\n".join(lines)


def render_markdown(report: AuditReport) -> str:
    lines: List[str] = []
    header = f"### {report.title}"
    if report.score is not None:
        grade = report.grade or compute_grade(report.score)
        header += f" — {report.score}/100 (Grade {grade})"
    lines.append(header)
    if report.host_summary:
        lines.append(f"**{report.summary_label}:** `{redact_sensitive(report.host_summary)}`")
    lines.append("")
    if report.insights:
        for ins in report.insights:
            lines.append(f"- {redact_sensitive(ins)}")
        lines.append("")

    offers = report.extra.get("offers") if isinstance(report.extra, dict) else None
    if isinstance(offers, list) and offers:
        lines.append("| # | Provider & Plan | Promo -> Renewal | 24m TCO | Specs | Port 25 | Verified | Fact-Check |")
        lines.append("| --- | --- | --- | --- | --- | --- | --- | --- |")
        for idx, o in enumerate(offers[:5], 1):
            cur = str(o.get("currency") or "USD").upper()
            period = str(o.get("billing_period") or "monthly").lower()
            promo = o.get("promo_price") or o.get("renewal_price")
            renew = o.get("renewal_price") or promo
            promo_s = f"{promo} {cur}" if isinstance(promo, (int, float)) and float(promo) > 0 else "Not disclosed"
            renew_s = f"{renew} {cur}" if isinstance(renew, (int, float)) and float(renew) > 0 else "Not disclosed"
            unit = "/hr" if period == "hourly" else "/mo"
            pr_col = promo_s + unit if promo_s == renew_s else f"{promo_s}{unit} -> {renew_s}{unit}"
            if isinstance(promo, (int, float)) and float(promo) > 0:
                p_num = float(promo)
                r_num = float(renew) if isinstance(renew, (int, float)) and float(renew) > 0 else p_num
                tco_col = f"{round(p_num * 730 * 24):,} {cur} (730h/mo)" if period == "hourly" else f"{(12 * p_num + 12 * r_num):.2f} {cur}"
            else:
                tco_col = "Not disclosed"
            vcpu = o.get("vcpu")
            ram = o.get("ram_gb")
            disk = o.get("storage_gb")
            v_s = f"{int(vcpu) if isinstance(vcpu, (int, float)) and float(vcpu).is_integer() else vcpu} vCPU" if isinstance(vcpu, (int, float)) and float(vcpu) > 0 else "Not disclosed"
            r_s = f"{ram} GB" if isinstance(ram, (int, float)) and float(ram) > 0 else "Not disclosed"
            d_s = f"{disk} GB" if isinstance(disk, (int, float)) and float(disk) > 0 else "Not disclosed"
            specs = "Not disclosed" if v_s == r_s == d_s == "Not disclosed" else f"{v_s} / {r_s} / {d_s}"
            p25_raw = str(o.get("port_25_policy") or "unknown").lower()
            p25 = "Not disclosed" if p25_raw in ("unknown", "", "none") else p25_raw
            ver_s = str(o.get("last_verified_at") or "")[:10] or "Not disclosed"
            url = o.get("fact_check_url", "")
            lines.append(
                f"| {idx} | {o.get('provider', '')} · {o.get('plan_name', '')} | "
                f"{pr_col} | {tco_col} | {specs} | {p25} | {ver_s} | [Verify]({url}) |"
            )
    else:
        lines.append("| Check | Status | Result | Notes |")
        lines.append("| --- | --- | --- | --- |")

        icon_map = {
            STATUS_PASS: "PASS",
            STATUS_WARN: "WARN",
            STATUS_FAIL: "CRITICAL",
            STATUS_INFO: "INFO",
        }
        for item in report.items:
            notes = redact_sensitive(item.detail)
            if item.fix:
                fix_clean = redact_sensitive(item.fix)
                notes = f"{notes} Fix: `{fix_clean}`".strip()
            lines.append(
                f"| {item.label} | {icon_map.get(item.status, 'INFO')} | "
                f"{redact_sensitive(item.value)} | {notes} |"
            )

    lines.append("")
    if report.verdict:
        lines.append(f"**Verdict:** {redact_sensitive(report.verdict)}")
    refs = resolve_citations(report.citation_keys)
    ref_links = " · ".join(f"[{c['title']}]({c['url']})" for c in refs)
    lines.append(
        f"> Definitions: [{SCI_STANDARD_META['standard_id']}]({SCI_STANDARD_META['standard_url']}) · "
        f"[Standards Registry]({SCI_STANDARD_META['methodology_url']}) · "
        f"[GitHub]({SCI_STANDARD_META['repository_url']}) · [DOI]({SCI_STANDARD_META['doi_url']})"
    )
    if ref_links:
        lines.append(f"> Scoped engineering basis: {ref_links}")
    return "\n".join(lines)


def render_json(report: AuditReport) -> str:
    payload = {
        "title": report.title,
        "subtitle": report.subtitle,
        "host_summary": report.host_summary,
        "score": report.score,
        "grade": report.grade,
        "verdict": report.verdict,
        "deep_link": report.deep_link,
        "standard": SCI_STANDARD_META,
        "citations": resolve_citations(report.citation_keys),
        "counts": report.counts(),
        "insights": report.insights,
        "next_commands": [{"command": c, "reason": r} for c, r in report.next_commands],
        "items": [
            {
                "label": item.label,
                "status": item.status,
                "value": item.value,
                "detail": item.detail,
                "fix": item.fix,
            }
            for item in report.items
        ],
        "extra": report.extra,
    }
    return json.dumps(payload, indent=2)
