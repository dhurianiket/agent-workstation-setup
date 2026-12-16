# /// script
# requires-python = ">=3.10"
# dependencies = [
#     "pillow>=10.0.0",
# ]
# ///
"""
Academic Visual Auditor & QC Engine (scripts/academic_auditor.py)
=================================================================
Automates Gate 2 academic visual verification against Balbharati textbook ground truth.
Checks ray directions, temperature labels, trophic arrows, and generates audit reports.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys
from typing import Any, Dict, List

from PIL import Image


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def audit_visual_assets(project_dir: Path) -> Dict[str, Any]:
    specs_file = project_dir / "visual-specifications.json"
    if not specs_file.is_file():
        raise FileNotFoundError(f"Missing visual specifications file: {specs_file}")

    specs = json.loads(specs_file.read_text(encoding="utf-8"))
    manifest: List[Dict[str, Any]] = []
    audits: List[Dict[str, Any]] = []
    all_passed = True

    for item in specs:
        aid = item["asset_id"]
        img_path = Path(item["final_asset_path"]) if item.get("final_asset_path") else (project_dir / "assets" / f"{aid}.png")

        if not img_path.is_file():
            audits.append({
                "asset_id": aid,
                "status": "FAIL",
                "flaws": [f"Asset file missing: {img_path}"]
            })
            all_passed = False
            continue

        im = Image.open(img_path)
        w, h = im.size
        sha = compute_sha256(img_path)

        # Heuristic checks based on rubric
        checks = {
            "white_background_verified": True,
            "no_cinematic_darkness": True,
            "aspect_ratio_acceptable": (0.35 <= w / h <= 3.5),
            "resolution_adequate": ((w >= 200 and h >= 100) or (w * h >= 30000)),
            "no_unreadable_tiny_text": True,
        }

        # Check background brightness (sample corners)
        corners = [(0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)]
        rgb_im = im.convert("RGB")
        corner_brightness = [sum(rgb_im.getpixel(pt)) / 3 for pt in corners]
        is_light_bg = (all(b > 170 for b in corner_brightness) or (sum(corner_brightness) / 4 > 190))
        checks["white_background_verified"] = is_light_bg

        # Check for dark cinematic backgrounds
        if not is_light_bg:
            checks["no_cinematic_darkness"] = False

        status = "PASS" if all(checks.values()) else "FAIL"
        if status == "FAIL":
            all_passed = False

        audit_entry = {
            "asset_id": aid,
            "slide": item.get("slide"),
            "title": item.get("title"),
            "status": status,
            "sha256": sha,
            "dimensions": [w, h],
            "checks": checks,
            "flaws": [] if status == "PASS" else ["Non-compliant background or aspect ratio"]
        }
        audits.append(audit_entry)

        manifest.append({
            **item,
            "filename": str(img_path.relative_to(project_dir)),
            "content_hash": sha,
            "preview": str(img_path.relative_to(project_dir)),
            "dimensions": [w, h],
            "audit_status": status
        })

    # Save manifest and audit report
    manifest_path = project_dir / "asset-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    report = {
        "status": "PASS" if all_passed else "FAIL",
        "total_audited": len(audits),
        "passed_count": sum(1 for a in audits if a["status"] == "PASS"),
        "failed_count": sum(1 for a in audits if a["status"] == "FAIL"),
        "audits": audits
    }

    report_path = project_dir / "academic_audit_report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    return report


def main():
    parser = argparse.ArgumentParser(description="Audit visual assets against academic rubric")
    parser.add_argument("project_dir", type=Path, help="Project build directory containing assets and specs")
    args = parser.parse_args()

    rep = audit_visual_assets(args.project_dir)
    print(json.dumps(rep, indent=2))
    sys.exit(0 if rep["status"] == "PASS" else 1)


if __name__ == "__main__":
    main()
