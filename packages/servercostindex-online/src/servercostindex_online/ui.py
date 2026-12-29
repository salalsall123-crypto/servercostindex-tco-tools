"""Zero-dependency terminal UI, color theme, scorecard, and Markdown/JSON renderer."""

from dataclasses import dataclass, field
import json
import os
import re
import sys
from typing import List, Optional, Dict, Any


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


def render_terminal(report: AuditReport, theme: Theme) -> str:
    lines: List[str] = []
    width = 68

    if theme.ascii:
        hz = "-"
    else:
        hz = "─"

    rule = theme.border(f"  {hz * (width - 2)}")
    title_line = f"  {theme.brand(report.title)}  {theme.muted(report.subtitle)}"
    lines.append("")
    lines.append(rule)
    lines.append(title_line)
    lines.append(rule)

    if report.host_summary:
        lines.append(f"  {theme.muted('Host:')} {theme.bold(report.host_summary)}")
        lines.append("")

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
        lines.append(f"**Host:** `{redact_sensitive(report.host_summary)}`")
    lines.append("")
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
    lines.append(
        f"_Audited with `uvx servercostindex-online` (read-only) · {report.deep_link}_"
    )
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
        "counts": report.counts(),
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
