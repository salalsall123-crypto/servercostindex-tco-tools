"""15-second read-only VPS hardware, steal %, 4K IOPS, and OOM truth check."""

import os
import platform
import shutil
import statistics
import subprocess
import tempfile
import time
from typing import Dict, List, Optional, Tuple

from .ui import (
    AuditReport,
    CheckItem,
    STATUS_FAIL,
    STATUS_INFO,
    STATUS_PASS,
    STATUS_WARN,
    compute_grade,
)


def _read_text(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def _run_cmd(cmd: List[str], timeout: int = 4) -> Tuple[int, str]:
    try:
        proc = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout,
            check=False,
        )
        return proc.returncode, (proc.stdout or proc.stderr).strip()
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""


def classify_cpu_generation(model_name: str) -> Tuple[str, str]:
    """Return (generation_label, status) from CPU model string."""
    lower = model_name.lower()
    if any(k in lower for k in ("9654", "9554", "9354", "9124", "9754", "epyc 9", "9950x", "7950x", "9900x")):
        return "Modern Zen 4 / Zen 5", STATUS_PASS
    if any(k in lower for k in ("7763", "7543", "7443", "7313", "epyc 7", "5950x", "5900x")):
        return "Zen 3 / EPYC Milan", STATUS_PASS
    if any(k in lower for k in ("7551", "7401", "7351", "7281", "3900x", "3700x")):
        return "Older Zen 1 / Zen 2", STATUS_WARN
    if "xeon" in lower:
        if any(k in lower for k in ("e5-26", "e5-16", "e3-12", " v2", " v3", " v4")):
            return "Legacy Xeon E5/E3 (2013-2016 era)", STATUS_WARN
        if any(k in lower for k in ("gold", "platinum", "silver", "e-23", "e-24", "84", "83", "64", "63")):
            return "Modern Xeon Scalable / E-23xx+", STATUS_PASS
        return "Intel Xeon", STATUS_INFO
    if "qemu virtual cpu" in lower or "common kvm" in lower:
        return "Masked Generic vCPU (provider hides silicon)", STATUS_WARN
    if any(k in lower for k in ("neoverse", "ampere", "altra", "graviton", "apple")):
        return "ARM64 Server Silicon", STATUS_PASS
    return "Standard x86_64 / Unknown Gen", STATUS_INFO


def detect_virtualization() -> Tuple[str, str]:
    rc, out = _run_cmd(["systemd-detect-virt"])
    if rc == 0 and out:
        v = out.lower()
        if v in ("openvz", "lxc"):
            return f"{out} (shared kernel — noisy-neighbor / Docker limits)", STATUS_WARN
        if v == "none":
            return "Bare Metal (dedicated)", STATUS_PASS
        return f"{out} (dedicated kernel)", STATUS_PASS
    cpuinfo = _read_text("/proc/cpuinfo").lower()
    if "hypervisor" in cpuinfo:
        return "KVM / Hypervisor", STATUS_PASS
    if os.path.exists("/proc/user_beancounters"):
        return "OpenVZ (legacy container)", STATUS_WARN
    return platform.system(), STATUS_INFO


def sample_proc_stat(duration_sec: float = 1.5) -> Optional[Dict[str, float]]:
    """Measure %steal, %iowait, and %idle over a short window using /proc/stat."""
    def _parse() -> Optional[List[int]]:
        content = _read_text("/proc/stat")
        for line in content.splitlines():
            if line.startswith("cpu "):
                parts = line.split()[1:]
                return [int(x) for x in parts[:8]]
        return None

    t1 = _parse()
    if not t1:
        return None
    time.sleep(duration_sec)
    t2 = _parse()
    if not t2:
        return None

    deltas = [b - a for a, b in zip(t1, t2)]
    total = sum(deltas)
    if total <= 0:
        return None
    # fields: user, nice, system, idle, iowait, irq, softirq, steal
    iowait = (deltas[4] / total) * 100.0 if len(deltas) > 4 else 0.0
    steal = (deltas[7] / total) * 100.0 if len(deltas) > 7 else 0.0
    busy = ((total - deltas[3] - (deltas[4] if len(deltas) > 4 else 0)) / total) * 100.0
    return {"steal": steal, "iowait": iowait, "busy": busy}


def probe_4k_write_iops(count: int = 256) -> Optional[float]:
    """Quick, non-destructive 4K fsync write IOPS probe in /tmp (~1-2 seconds)."""
    block = b"S" * 4096
    fd = None
    path = None
    try:
        fd, path = tempfile.mkstemp(prefix="sci_probe_", suffix=".tmp")
        start = time.perf_counter()
        for i in range(count):
            os.lseek(fd, (i % 64) * 4096, os.SEEK_SET)
            os.write(fd, block)
            os.fsync(fd)
        elapsed = max(0.001, time.perf_counter() - start)
        return count / elapsed
    except OSError:
        return None
    finally:
        if fd is not None:
            try:
                os.close(fd)
            except OSError:
                pass
        if path and os.path.exists(path):
            try:
                os.unlink(path)
            except OSError:
                pass


def parse_meminfo() -> Dict[str, int]:
    """Return total_mb, avail_mb, swap_total_mb from /proc/meminfo."""
    raw = _read_text("/proc/meminfo")
    vals: Dict[str, int] = {}
    for line in raw.splitlines():
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        num = v.strip().split()[0]
        if num.isdigit():
            vals[k.strip()] = int(num) // 1024
    return {
        "total_mb": vals.get("MemTotal", 0),
        "avail_mb": vals.get("MemAvailable", 0),
        "swap_mb": vals.get("SwapTotal", 0),
    }


def check_oom_kills() -> Tuple[Optional[int], str]:
    rc, out = _run_cmd(["dmesg", "-T"])
    if rc != 0:
        rc, out = _run_cmd(["dmesg"])
    if rc != 0 or not out:
        return None, "dmesg restricted (run with sudo for OOM kernel log check)"
    hits = [line for line in out.splitlines() if "oom-killer" in line.lower() or "out of memory: killed" in line.lower()]
    return len(hits), hits[-1] if hits else ""


def run_vps_audit(quick: bool = False, repeat: int = 1) -> AuditReport:
    runs = max(1, min(10, int(repeat)))
    items: List[CheckItem] = []
    score = 100

    # 1. CPU Model & Generation
    cpuinfo = _read_text("/proc/cpuinfo")
    cpu_model = platform.processor() or "Unknown CPU"
    vcpus = os.cpu_count() or 1
    for line in cpuinfo.splitlines():
        if line.lower().startswith("model name"):
            cpu_model = line.split(":", 1)[1].strip()
            break
    gen_label, gen_status = classify_cpu_generation(cpu_model)
    if gen_status == STATUS_WARN:
        score -= 10
    items.append(
        CheckItem(
            label="CPU Silicon",
            status=gen_status,
            value=f"{vcpus} vCPU · {cpu_model}",
            detail=f"Class: {gen_label}",
        )
    )

    # 2. Virtualization
    virt_label, virt_status = detect_virtualization()
    if virt_status == STATUS_WARN:
        score -= 10
    items.append(CheckItem(label="Virtualization", status=virt_status, value=virt_label))

    # 3. CPU Steal & I/O Wait (supports SPEC RG-2019-03 multi-run median)
    steal_samples: List[float] = []
    iowait_samples: List[float] = []
    for _ in range(runs):
        s = sample_proc_stat(0.4 if quick else 1.0 if runs > 1 else 1.5)
        if s is not None:
            steal_samples.append(s["steal"])
            iowait_samples.append(s["iowait"])
    if steal_samples:
        steal = statistics.median(steal_samples)
        iowait = statistics.median(iowait_samples)
        if steal >= 10.0:
            steal_status = STATUS_FAIL
            score -= 25
            steal_detail = "Severe CPU overselling (>=10% steal). Noisy neighbors are throttling you."
        elif steal >= 3.0:
            steal_status = STATUS_WARN
            score -= 12
            steal_detail = "Moderate CPU contention (3–10% steal)."
        else:
            steal_status = STATUS_PASS
            steal_detail = "Healthy (<3% steal threshold)."
        if runs > 1:
            steal_detail += f" · Median of {len(steal_samples)} runs min={min(steal_samples):.1f}% max={max(steal_samples):.1f}%"
        items.append(
            CheckItem(
                label="CPU Steal (%st)",
                status=steal_status,
                value=f"{steal:.1f}% steal · {iowait:.1f}% iowait" + (f" (median N={runs})" if runs > 1 else ""),
                detail=steal_detail,
            )
        )
        if iowait >= 15.0:
            score -= 12
            items.append(
                CheckItem(
                    label="Disk I/O Wait",
                    status=STATUS_WARN,
                    value=f"{iowait:.1f}% iowait",
                    detail="Storage queue saturation detected.",
                )
            )
    else:
        items.append(
            CheckItem(
                label="CPU Steal (%st)",
                status=STATUS_INFO,
                value="Linux /proc/stat unavailable on this OS",
            )
        )

    # 4. 4K Sync IOPS Probe (median across --repeat runs)
    iops_samples: List[float] = []
    if not quick:
        for _ in range(runs):
            sample = probe_4k_write_iops(128)
            if sample is not None:
                iops_samples.append(sample)
    if iops_samples:
        iops = statistics.median(iops_samples)
        if iops < 500:
            iops_status = STATUS_FAIL
            score -= 18
            iops_detail = "Very slow sync 4K IOPS (<500) — HDD or heavily throttled network storage."
        elif iops < 2500:
            iops_status = STATUS_WARN
            score -= 8
            iops_detail = "Moderate 4K sync IOPS (500–2,500). Databases may stall under load."
        else:
            iops_status = STATUS_PASS
            iops_detail = "Fast NVMe-grade sync 4K IOPS."
        if len(iops_samples) > 1:
            iops_detail += f" · Median of {len(iops_samples)} runs min={min(iops_samples):,.0f} max={max(iops_samples):,.0f}"
        else:
            iops_detail += " · Single run (use --repeat 5 for multi-run variance)"
        items.append(
            CheckItem(
                label="4K Sync IOPS",
                status=iops_status,
                value=f"{iops:,.0f} IOPS",
                detail=iops_detail,
            )
        )

    # 5. RAM & Swap / OOM Risk
    mem = parse_meminfo()
    if mem["total_mb"] > 0:
        total_gb = mem["total_mb"] / 1024.0
        swap_mb = mem["swap_mb"]
        if mem["total_mb"] <= 2200 and swap_mb == 0:
            score -= 12
            items.append(
                CheckItem(
                    label="RAM & Swap",
                    status=STATUS_WARN,
                    value=f"{total_gb:.1f} GB RAM · 0 MB Swap",
                    detail="Low-RAM host with no swap/zram is prone to sudden OOM kills.",
                    fix="sudo apt-get update && sudo apt-get install -y zram-tools",
                )
            )
        else:
            items.append(
                CheckItem(
                    label="RAM & Swap",
                    status=STATUS_PASS,
                    value=f"{total_gb:.1f} GB RAM · {swap_mb} MB Swap",
                    detail=f"Available now: {mem['avail_mb']} MB",
                )
            )

    # 6. Disk Space & Inodes
    try:
        st = os.statvfs("/")
        total_bytes = st.f_blocks * st.f_frsize
        free_bytes = st.f_bavail * st.f_frsize
        used_pct = 100.0 * (1.0 - (free_bytes / total_bytes)) if total_bytes else 0.0
        inode_pct = 100.0 * (1.0 - (st.f_favail / st.f_files)) if st.f_files else 0.0
        disk_status = STATUS_PASS
        if used_pct >= 90.0 or inode_pct >= 90.0:
            disk_status = STATUS_FAIL
            score -= 15
        elif used_pct >= 80.0 or inode_pct >= 80.0:
            disk_status = STATUS_WARN
            score -= 6
        items.append(
            CheckItem(
                label="Root Disk & Inodes",
                status=disk_status,
                value=f"{used_pct:.0f}% disk used · {inode_pct:.0f}% inodes used",
                detail=f"Free: {free_bytes / (1024**3):.1f} GB",
            )
        )
    except (OSError, AttributeError):
        pass

    # 7. OOM Killer History
    oom_count, last_oom = check_oom_kills()
    if oom_count is not None:
        if oom_count > 0:
            score -= 15
            items.append(
                CheckItem(
                    label="OOM Killer History",
                    status=STATUS_FAIL,
                    value=f"{oom_count} OOM kill(s) since boot",
                    detail=last_oom[:100],
                    fix="Inspect `dmesg -T | grep -i oom` and add zram/swap or cap container memory.",
                )
            )
        else:
            items.append(
                CheckItem(
                    label="OOM Killer History",
                    status=STATUS_PASS,
                    value="0 OOM kills since boot",
                )
            )

    score = max(0, min(100, score))
    grade = compute_grade(score)
    host_summary = f"{platform.system()} {platform.release()} · {vcpus} vCPU · {platform.machine()}"

    if score >= 85:
        verdict = "Healthy node — no obvious CPU overselling or storage throttling detected."
    elif score >= 65:
        verdict = "Usable node with minor contention or configuration warnings."
    else:
        verdict = "High oversell or stability risk — benchmark full YABS before committing long-term."

    return AuditReport(
        title="servercostindex-online · Day-1 VPS Truth Card",
        subtitle="(read-only)",
        host_summary=host_summary,
        items=items,
        score=score,
        grade=grade,
        verdict=verdict,
        deep_link="https://servercostindex.online/en/tools/yabs-node-analyzer/",
        deep_link_label="Compare non-oversold peers",
        citation_keys=["spec_rg_2019_03", "nist_800_145"],
        extra={"cpu_model": cpu_model, "vcpus": vcpus},
    )
