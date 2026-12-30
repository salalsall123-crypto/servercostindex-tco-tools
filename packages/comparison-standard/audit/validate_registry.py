#!/usr/bin/env python3
"""Validate standards-registry.json against standards-registry.schema.json and SEC-03 rules."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path


def validate_registry(base_dir: Path) -> int:
    schema_path = base_dir / "schemas" / "standards-registry.schema.json"
    data_path = base_dir / "standards-registry.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    data = json.loads(data_path.read_text(encoding="utf-8"))

    errors: list[str] = []
    top_req = set(schema["required"])
    if set(data.keys()) != top_req:
        errors.append(f"Top-level keys mismatch: {sorted(set(data.keys()) ^ top_req)}")
    if data.get("registry_version") != "SCI-STD-2027.1":
        errors.append(f"Unexpected registry_version: {data.get('registry_version')}")

    entry_schema = schema["$defs"]["StandardRegistryEntry"]
    req = set(entry_schema["required"])
    props = entry_schema["properties"]
    stds = data.get("standards", [])
    if not stds:
        errors.append("standards array is empty")

    seen_ids: set[str] = set()
    jan1_living: list[tuple[str, str, str]] = []
    generic_urls: list[tuple[str, str]] = []

    for idx, entry in enumerate(stds):
        sid = str(entry.get("standard_id") or f"index_{idx}")
        if sid in seen_ids:
            errors.append(f"Duplicate standard_id: {sid}")
        seen_ids.add(sid)

        if set(entry.keys()) != req:
            errors.append(f"{sid}: key diff {sorted(set(entry.keys()) ^ req)}")

        for key, val in entry.items():
            if key not in props:
                continue
            prop = props[key]
            if prop.get("type") == "string":
                if not isinstance(val, str):
                    errors.append(f"{sid}.{key}: expected str, got {type(val).__name__}")
                    continue
                if "minLength" in prop and len(val) < prop["minLength"]:
                    errors.append(f"{sid}.{key}: length {len(val)} < {prop['minLength']}")
                if "maxLength" in prop and len(val) > prop["maxLength"]:
                    errors.append(f"{sid}.{key}: length {len(val)} > {prop['maxLength']}")
                if "enum" in prop and val not in prop["enum"]:
                    errors.append(f"{sid}.{key}: invalid enum '{val}'")
                if "pattern" in prop and not re.match(prop["pattern"], val):
                    errors.append(f"{sid}.{key}: pattern mismatch '{val}'")
            elif prop.get("type") == "integer":
                if not isinstance(val, int) or isinstance(val, bool):
                    errors.append(f"{sid}.{key}: expected int")
                else:
                    if "minimum" in prop and val < prop["minimum"]:
                        errors.append(f"{sid}.{key}: {val} < {prop['minimum']}")
                    if "maximum" in prop and val > prop["maximum"]:
                        errors.append(f"{sid}.{key}: {val} > {prop['maximum']}")
            elif prop.get("type") == "array":
                if not isinstance(val, list) or len(val) < prop.get("minItems", 0):
                    errors.append(f"{sid}.{key}: invalid array")
                    continue
                if prop.get("uniqueItems") and len(set(val)) != len(val):
                    errors.append(f"{sid}.{key}: duplicate items")
                item_schema = prop.get("items", {})
                if "enum" in item_schema:
                    for item in val:
                        if item not in item_schema["enum"]:
                            errors.append(f"{sid}.{key}: invalid item '{item}'")
                if "minLength" in item_schema or "maxLength" in item_schema:
                    for item in val:
                        if not isinstance(item, str) or len(item) < item_schema.get("minLength", 0) or len(item) > item_schema.get("maxLength", 10_000):
                            errors.append(f"{sid}.{key}: invalid array string length")

        pub_date = str(entry.get("publication_date", ""))
        lifecycle = str(entry.get("lifecycle_status", ""))
        if re.search(r"-01-01$", pub_date) and lifecycle == "Active":
            jan1_living.append((sid, pub_date, lifecycle))

        url = str(entry.get("official_source", ""))
        if re.match(r"^https?://(www\.)?(ietf\.org/?|iso\.org/standards\.html|tpc\.org/?|dl\.acm\.org/?)$", url):
            generic_urls.append((sid, url))

        # SEC-03 check: ensure no accidental pricing dollar/euro offer dump inside registry text
        blob = json.dumps(entry)
        if "vps_offers" in blob or "monthly_usd" in blob:
            errors.append(f"{sid}: SEC-03 violation keyword found")

    groups = sorted({int(s["group_number"]) for s in stds if "group_number" in s})
    prio = {p: sum(1 for s in stds if s.get("priority_tier") == p) for p in ("P0", "P1", "P2")}
    print(f"VERSION={data.get('registry_version')} COUNT={len(stds)} GROUPS={groups} PRIORITY={prio}")
    print(f"ACTIVE_JAN1_DATES={jan1_living}")
    print(f"GENERIC_ROOT_URLS={generic_urls}")
    print(f"SCHEMA_ERRORS={errors}")

    return 1 if (errors or generic_urls) else 0


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    sys.exit(validate_registry(root))
