#!/usr/bin/env python3
"""Conservative validator for project audio-source rights metadata.

This validates declared metadata only. It cannot prove that a license claim is
true; the original source page must still be checked by a human and captured in
project evidence.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

DEFAULT_ALLOWED = {"CC0-1.0", "CC-BY-4.0", "CC-BY-3.0", "CC-BY-2.0", "CC-BY-1.0"}

def validate(data: dict[str, Any], allowed: set[str]) -> list[str]:
    errors: list[str] = []
    assets = data.get("assets")
    if not isinstance(assets, list):
        return ["`assets` must be an array"]
    seen: set[str] = set()
    for i, asset in enumerate(assets):
        prefix = f"assets[{i}]"
        if not isinstance(asset, dict):
            errors.append(f"{prefix} must be an object")
            continue
        asset_id = str(asset.get("id", "")).strip()
        if not asset_id or asset_id.startswith("replace-"):
            errors.append(f"{prefix}.id must be a real stable identifier")
        elif asset_id in seen:
            errors.append(f"{prefix}.id duplicates {asset_id!r}")
        seen.add(asset_id)

        for field in ("title", "creator", "sourceUrl", "licenseId", "licenseUrl", "localPath", "sha256", "downloadedAt"):
            if not str(asset.get(field, "")).strip():
                errors.append(f"{prefix}.{field} is required")
        license_id = str(asset.get("licenseId", "")).upper()
        if license_id not in allowed:
            errors.append(f"{prefix}.licenseId {license_id!r} is not in the conservative allowlist {sorted(allowed)}")
        if "NC" in license_id or "ND" in license_id:
            errors.append(f"{prefix}.licenseId is non-commercial or no-derivatives; do not use by default")
        if asset.get("commercialUseAllowed") is not True:
            errors.append(f"{prefix}.commercialUseAllowed must be explicitly true")
        if asset.get("derivativesAllowed") is not True:
            errors.append(f"{prefix}.derivativesAllowed must be explicitly true for editing")
        if asset.get("sourcePageVerified") is not True:
            errors.append(f"{prefix}.sourcePageVerified must be true after checking the original source page")
        if asset.get("attributionRequired") is True and not str(asset.get("attributionText", "")).strip():
            errors.append(f"{prefix}.attributionText is required for an attribution-required asset")
        if not re.fullmatch(r"[0-9a-fA-F]{64}", str(asset.get("sha256", ""))):
            errors.append(f"{prefix}.sha256 must be a 64-character hexadecimal digest")
        if not isinstance(asset.get("durationSeconds"), (float, int)) or asset.get("durationSeconds", 0) <= 0:
            errors.append(f"{prefix}.durationSeconds must be greater than zero")
        if not isinstance(asset.get("sampleRate"), int) or asset.get("sampleRate", 0) <= 0:
            errors.append(f"{prefix}.sampleRate must be a positive integer")
        if not isinstance(asset.get("channels"), int) or asset.get("channels", 0) not in (1, 2):
            errors.append(f"{prefix}.channels must be 1 or 2")
    return errors

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="Path to audio/sources.json")
    parser.add_argument("--allow-license", action="append", default=[], help="Extra verified license identifiers to allow")
    args = parser.parse_args()
    try:
        data = json.loads(args.manifest.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"ERROR: cannot read manifest: {exc}", file=sys.stderr)
        return 2
    errors = validate(data, DEFAULT_ALLOWED | {x.upper() for x in args.allow_license})
    if errors:
        for error in errors:
            print(f"FAIL: {error}")
        return 1
    print(f"PASS: metadata fields for {len(data['assets'])} audio assets are complete. Source-page verification still requires human evidence.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
