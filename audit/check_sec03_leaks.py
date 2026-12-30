#!/usr/bin/env python3
"""SEC-03 anti-leak check across packages/comparison-standard before public repo sync."""
from __future__ import annotations

import json
import sys
from pathlib import Path

FORBIDDEN_KEYS = {"vps_offers", "affiliate_url", "order_url", "raw_catalog", "internal_dataset"}


def scan_repo(root: Path) -> int:
    errors: list[str] = []
    for p in root.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in (".json", ".md", ".py", ".ts", ".csv", ".txt"):
            continue
        if p.name == "check_sec03_leaks.py" or "audit" in p.parts and p.name == "validate_registry.py":
            continue
        text = p.read_text(encoding="utf-8", errors="replace")
        for key in FORBIDDEN_KEYS:
            if f'"{key}"' in text or f"{key}:" in text:
                errors.append(f"{p.relative_to(root)}: forbidden key '{key}'")
        if p.suffix.lower() == ".json":
            try:
                obj = json.loads(text)
            except json.JSONDecodeError as exc:
                errors.append(f"{p.relative_to(root)}: invalid JSON ({exc})")
                continue
            if isinstance(obj, list) and len(obj) > 25:
                errors.append(f"{p.relative_to(root)}: oversized array ({len(obj)} > 25)")
            if isinstance(obj, dict):
                for k, v in obj.items():
                    if k != "standards" and isinstance(v, list) and len(v) > 25:
                        errors.append(f"{p.relative_to(root)}.{k}: oversized array ({len(v)} > 25)")
    print(f"SEC03_SCAN_ERRORS={errors}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(scan_repo(Path(__file__).resolve().parent.parent))
