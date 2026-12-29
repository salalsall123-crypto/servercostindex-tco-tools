"""Read-only Cloud GPU, topology, CUDA/vLLM compatibility, and VRAM sanity check."""

import platform
import subprocess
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


def _run(cmd: List[str], timeout: int = 5) -> Tuple[int, str]:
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


def evaluate_driver_cuda_matrix(driver_ver: str, gpu_name: str) -> Dict[str, str]:
    """Classify NVIDIA driver + GPU architecture against known vLLM/PyTorch pitfalls."""
    try:
        major = int(driver_ver.split(".")[0])
    except (ValueError, IndexError):
        major = 0

    lower_gpu = gpu_name.lower()
    is_blackwell = any(k in lower_gpu for k in ("5090", "5080", "b200", "b100", "gb200", "rtx pro 6000"))

    if is_blackwell and major < 570:
        return {
            "status": STATUS_FAIL,
            "summary": f"Driver {driver_ver} too old for Blackwell (sm_120/sm_100)",
            "detail": "Blackwell GPUs require Driver >= 570 + CUDA 12.8+ / PyTorch nightly cu128.",
            "fix": "Upgrade host driver >= 570 and use: docker pull vllm/vllm-openai:latest",
        }
    if major > 0 and major < 535:
        return {
            "status": STATUS_FAIL,
            "summary": f"Driver {driver_ver} is below CUDA 12.2+ baseline",
            "detail": "High risk of CUDA Error 803 (system has unsupported display driver / cuda driver).",
            "fix": "Use a CUDA 11.8 PyTorch wheel or request a host with Driver >= 550.",
        }
    if 535 <= major < 550:
        return {
            "status": STATUS_WARN,
            "summary": f"Driver {driver_ver} (CUDA 12.2 max)",
            "detail": "Avoid cu124/cu126 containers that require Driver >= 550; pin CUDA 12.1/12.2 images.",
            "fix": "pip install torch --index-url https://download.pytorch.org/whl/cu121",
        }
    return {
        "status": STATUS_PASS,
        "summary": f"Driver {driver_ver} (CUDA 12.4–12.8+ ready)",
        "detail": "Compatible with current vLLM & PyTorch cu124/cu126 containers.",
        "fix": "",
    }


def estimate_vram_fit(total_vram_gb: float) -> str:
    if total_vram_gb >= 78:
        return "Fits 70B Q4_K_M / FP8 (32k+ ctx) or 32B BF16 comfortably"
    if total_vram_gb >= 44:
        return "Fits 70B Q4_K_M (tight ctx) or 32B Q4_K_M / FP8 (32k+ ctx)"
    if total_vram_gb >= 22:
        return "Fits 32B Q4_K_M (8k ctx) or 8B–14B BF16/FP8 comfortably"
    if total_vram_gb >= 14:
        return "Fits 14B Q4_K_M or 8B Q8_0 (8k–16k ctx)"
    return "Fits 7B–8B Q4_K_M (4k–8k ctx)"


def run_gpu_audit() -> AuditReport:
    items: List[CheckItem] = []
    score = 100

    rc, out = _run(
        [
            "nvidia-smi",
            "--query-gpu=name,memory.total,driver_version,pcie.link.gen.current,pcie.link.width.current",
            "--format=csv,noheader,nounits",
        ]
    )
    if rc != 0 or not out:
        items.append(
            CheckItem(
                label="NVIDIA GPU",
                status=STATUS_INFO,
                value="No NVIDIA GPU / nvidia-smi detected on this host",
                detail="Run `sci gpu` on your RunPod / Vast.ai / Lambda / local ML box, or use `sci tco llm`.",
            )
        )
        return AuditReport(
            title="servercostindex-online · Cloud GPU & CUDA Pre-Flight",
            subtitle="(read-only)",
            host_summary=f"{platform.system()} {platform.release()} · {platform.machine()}",
            items=items,
            score=None,
            verdict="No local GPU detected — use the online CUDA/vLLM compatibility matrix.",
            deep_link="https://servercostindex.online/en/tools/cuda-vllm-compatibility/",
            deep_link_label="CUDA & vLLM Compatibility Matrix",
        )

    gpus = [line.split(",") for line in out.splitlines() if "," in line]
    gpu_count = len(gpus)
    total_vram_mb = 0.0
    driver_ver = ""
    first_name = ""

    for idx, cols in enumerate(gpus):
        name = cols[0].strip()
        vram_mb = float(cols[1].strip()) if cols[1].strip().isdigit() else 0.0
        drv = cols[2].strip()
        pcie_gen = cols[3].strip() if len(cols) > 3 else "?"
        pcie_w = cols[4].strip() if len(cols) > 4 else "?"
        total_vram_mb += vram_mb
        if idx == 0:
            first_name = name
            driver_ver = drv
        items.append(
            CheckItem(
                label=f"GPU {idx}",
                status=STATUS_PASS,
                value=f"{name} · {vram_mb / 1024.0:.0f} GB VRAM",
                detail=f"PCIe Gen{pcie_gen} x{pcie_w}",
            )
        )

    # Driver / CUDA / vLLM matrix
    compat = evaluate_driver_cuda_matrix(driver_ver, first_name)
    if compat["status"] == STATUS_FAIL:
        score -= 35
    elif compat["status"] == STATUS_WARN:
        score -= 12
    items.append(
        CheckItem(
            label="CUDA / vLLM Match",
            status=compat["status"],
            value=compat["summary"],
            detail=compat["detail"],
            fix=compat["fix"],
        )
    )

    # Multi-GPU NVLink vs PCIe topology
    if gpu_count > 1:
        rc_topo, out_topo = _run(["nvidia-smi", "topo", "-m"])
        if rc_topo == 0 and out_topo:
            has_nvlink = "NV" in out_topo
            items.append(
                CheckItem(
                    label="Interconnect Topo",
                    status=STATUS_PASS if has_nvlink else STATUS_WARN,
                    value=f"{gpu_count}x GPUs · {'NVLink / SXM' if has_nvlink else 'PCIe-only (no NVLink)'}",
                    detail="Tensor parallelism across PCIe adds latency vs SXM/NVLink." if not has_nvlink else "High-bandwidth NVLink mesh.",
                )
            )
            if not has_nvlink:
                score -= 10

    total_vram_gb = total_vram_mb / 1024.0
    items.append(
        CheckItem(
            label="LLM VRAM Capacity",
            status=STATUS_INFO,
            value=f"{total_vram_gb:.0f} GB total VRAM",
            detail=estimate_vram_fit(total_vram_gb),
        )
    )

    score = max(0, min(100, score))
    return AuditReport(
        title="servercostindex-online · Cloud GPU & CUDA Pre-Flight",
        subtitle="(read-only)",
        host_summary=f"{gpu_count}x {first_name} · Driver {driver_ver}",
        items=items,
        score=score,
        grade=compute_grade(score),
        verdict="GPU environment ready for inference." if score >= 80 else "Check driver/CUDA pin before pulling large weights.",
        deep_link="https://servercostindex.online/en/tools/cuda-vllm-compatibility/",
        deep_link_label="Full CUDA/vLLM Matrix & VRAM Calc",
    )
