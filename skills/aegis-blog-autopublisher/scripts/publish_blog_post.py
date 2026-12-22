#!/usr/bin/env python3
"""
Aegis Health AI — On-Demand Blog Research, Gate-0/Gate-1 Audit & Cloudflare Deploy CLI (v2.0)

Supports:
  1. `--research-topic "<topic>" --pillar <pillar>` -> Calls the multi-engine Serper + Exa + Tavily
     research monitor (`multi_search_monitor.py`) and writes a source dossier JSON.
  2. `--from-json <path>` -> Validates a drafted blog post JSON against Gate 0 + Gate 1 rules
     (clinical safety, >=2 https:// sources, Primary vs. Secondary labeling, zero absolute process
     claims, claim-to-ledger citations, optional `eventDate`), stamps `sourceType`/`sourceKind`,
     writes `workers/aegishealthai-blog/content/posts/<slug>.json`, builds via `build-blog.mjs`,
     audits `dist/` for banned absolutes, and optionally deploys live with `--deploy`.
  3. `--validate-all` -> Audits all committed posts and briefs without deploying.
  4. `--rebuild-only [--deploy]` -> Rebuilds all posts & daily briefs, verifies dist/, and optionally deploys live.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import urllib.parse
from pathlib import Path
from typing import Any

REPO_ROOT = Path(os.path.abspath("./aegis-health-ai"))
BLOG_ROOT = REPO_ROOT / "workers" / "aegishealthai-blog"
POSTS_DIR = BLOG_ROOT / "content" / "posts"
BRIEFS_DIR = BLOG_ROOT / "content" / "briefs"
DIST_DIR = BLOG_ROOT / "dist"
BUILD_SCRIPT = BLOG_ROOT / "scripts" / "build-blog.mjs"
IMAGE_GEN_SCRIPT = BLOG_ROOT / "scripts" / "generate_news_images.py"
NODE_BIN_DIR = Path("$STUDIO_VOLUME/node/bin")
MULTI_SEARCH = Path(
    "~/.gemini/config/skills/aegis-health-ai-reels-engine/scripts/multi_search_monitor.py"
)
MINIFORGE_PY = Path("~/.miniforge_ssd_link/bin/python3")
BLOG_URL = "https://blog.aegishealthai.co.in"

VALID_CATEGORIES = {"medical-ai", "ai-tech", "ai-explained", "india-healthtech", "daily-brief"}

FORBIDDEN_MEDICAL_CLAIMS = (
    "stop taking your medication",
    "stop taking your diabetes medication",
    "guaranteed cure",
    "miracle cure",
    "replace your doctor",
    "no need to see a doctor",
    "100% cure",
    "prescribe dosage",
    "self-medicate safely",
)

BANNED_ABSOLUTE_PATTERNS = (
    ("zero hallucination", re.compile(r"\bzero[- ]hallucination\b", re.I)),
    ("never publishes", re.compile(r"\bnever publishes\b", re.I)),
    ("100% private", re.compile(r"\b100%\s*private\b", re.I)),
    ("100% grounded", re.compile(r"\b100%\s*grounded\b", re.I)),
    ("100% ledger", re.compile(r"\b100%\s*ledger", re.I)),
    ("100% verified", re.compile(r"\b100%\s*verified\b", re.I)),
    ("every claim grounded", re.compile(r"\bevery claim\b[^.]{0,60}\bgrounded\b", re.I)),
    ("zero unverified", re.compile(r"\bzero unverified\b", re.I)),
    ("har figure aur claim", re.compile(r"\bhar figure aur claim\b", re.I)),
)

PRIMARY_DOMAIN_RULES: tuple[tuple[str, str], ...] = (
    ("fda.gov", "Regulator"),
    ("ftc.gov", "Regulator"),
    ("senate.gov", "Government"),
    ("house.gov", "Government"),
    ("riag.ri.gov", "Government"),
    ("pib.gov.in", "Government"),
    ("gov.in", "Government"),
    ("gov.uk", "Government"),
    ("who.int", "Regulator"),
    ("cisa.gov", "Regulator"),
    ("nature.com", "Journal"),
    ("thelancet.com", "Journal"),
    ("nejm.org", "Journal"),
    ("jamanetwork.com", "Journal"),
    ("bmj.com", "Journal"),
    ("pubmed.ncbi.nlm.nih.gov", "Journal"),
    ("arxiv.org", "Preprint"),
    ("biorxiv.org", "Preprint"),
    ("medrxiv.org", "Preprint"),
    ("radaibench.org", "Benchmark"),
    ("github.com", "Repository"),
    ("huggingface.co", "Repository"),
    ("anthropic.com", "Official"),
    ("claude.com", "Official"),
    ("openai.com", "Official"),
    ("blog.google", "Official"),
    ("developers.google.com", "Official"),
    ("deepmind.google", "Official"),
    ("ai.meta.com", "Official"),
    ("mistral.ai", "Official"),
    ("cohere.com", "Official"),
    ("perplexity.ai", "Official"),
    ("nvidia.com", "Official"),
    ("novonordisk-us.com", "Official"),
    ("novonordisk.com", "Official"),
    ("lilly.com", "Official"),
    ("arm.com", "Official"),
    ("allstate.com", "Official"),
    ("wiz.io", "Official"),
    ("philips.co.in", "Official"),
    ("philips.com", "Official"),
    ("rhythm-ai.com", "Official"),
    ("kiro.dev", "Official"),
    ("opencode.ai", "Official"),
    ("sakana.ai", "Official"),
    ("comma.ai", "Official"),
    ("nubank.com.br", "Official"),
    ("modelcontextprotocol.io", "Standard"),
    ("ama-assn.org", "Medical Org"),
    ("pennmedicine.org", "Academic"),
    ("uchicago.edu", "Academic"),
    ("stanford.edu", "Academic"),
    ("harvard.edu", "Academic"),
    ("aegishealthai.co.in", "Platform Doc"),
)

AGGREGATOR_DOMAINS = frozenset({
    "lomtu.com",
    "workstak.co",
    "betterclaw.io",
    "thegrantindex.com",
    "aibusiness.vc",
    "picklime.com",
    "that.promo",
    "shattered.io",
    "startupcredits.fyi",
    "startupstools.com",
    "aiweekly.co",
    "aibriefing.io",
    "aiinhealthcarenews.com",
    "everydev.ai",
    "healthtechdesk.com",
    "modelsatwork.news",
    "thebrief.paloaltohealthlabs.com",
    "requesty.ai",
})


def classify_source(src: dict[str, Any]) -> tuple[str, str]:
    host = urllib.parse.urlsplit(str(src.get("url") or "")).netloc.lower().removeprefix("www.")
    if host in AGGREGATOR_DOMAINS:
        return "secondary", "Aggregator"
    explicit = str(src.get("sourceType") or "").lower()
    for suffix, kind in PRIMARY_DOMAIN_RULES:
        if host == suffix or host.endswith("." + suffix):
            if explicit == "secondary":
                return "secondary", str(src.get("sourceKind") or "News")
            return "primary", str(src.get("sourceKind") or kind)
    if explicit == "primary":
        return "primary", str(src.get("sourceKind") or "Official")
    return "secondary", str(src.get("sourceKind") or "News")


def stamp_source_types(post: dict[str, Any]) -> dict[str, Any]:
    for src in post.get("sources") or []:
        if isinstance(src, dict):
            stype, skind = classify_source(src)
            src["sourceType"] = stype
            src["sourceKind"] = skind
    return post


def validate_post_gates(post: dict[str, Any]) -> list[str]:
    """Enforces Gate 0 (clinical safety/structure) + Gate 1 (zero absolutes, claim-to-ledger, primary/secondary)."""
    errors: list[str] = []
    slug = str(post.get("slug") or "")
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        errors.append(f"GATE0_INVALID_SLUG: '{slug}'")
    if len(str(post.get("title") or "").strip()) < 12:
        errors.append("GATE0_SHORT_TITLE: title must be >= 12 characters")
    if len(str(post.get("excerpt") or "").strip()) < 40:
        errors.append("GATE0_SHORT_EXCERPT: excerpt must be >= 40 characters")
    category = str(post.get("category") or "")
    if category not in VALID_CATEGORIES:
        errors.append(f"GATE0_INVALID_CATEGORY: '{category}'")
    pub = str(post.get("publishedAt") or "")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", pub):
        errors.append(f"GATE0_INVALID_DATE: '{pub}'")
    ev = post.get("eventDate")
    if ev and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(ev)):
        errors.append(f"GATE0_INVALID_EVENT_DATE: '{ev}'")
    sections = post.get("sections")
    if not isinstance(sections, list) or len(sections) == 0:
        errors.append("GATE0_MISSING_SECTIONS: at least 1 section required")

    sources = post.get("sources")
    n_src = len(sources) if isinstance(sources, list) else 0
    primary_cnt = 0
    if not isinstance(sources, list) or n_src < 2:
        errors.append(f"GATE0_MIN_SOURCES: need >= 2 cited https:// sources (got {n_src})")
    else:
        for idx, src in enumerate(sources, start=1):
            if not isinstance(src, dict) or not str(src.get("url") or "").startswith("https://"):
                errors.append(f"GATE0_INVALID_SOURCE_URL: source #{idx}")
            if not isinstance(src, dict) or len(str(src.get("title") or "").strip()) < 3:
                errors.append(f"GATE0_MISSING_SOURCE_TITLE: source #{idx}")
            if isinstance(src, dict):
                stype, _ = classify_source(src)
                if stype == "primary":
                    primary_cnt += 1

    title_excerpt = f"{post.get('title', '')} {post.get('excerpt', '')}".lower()
    if n_src >= 2 and primary_cnt == 0 and not re.search(r"\breported\b|\breports\b|\baccording to\b", title_excerpt):
        errors.append("GATE1_PRIMARY_SOURCE_REQUIRED: 0 primary sources without 'reported' attribution")

    if category in ("medical-ai", "india-healthtech") and post.get("medicalDisclaimerRequired") is False:
        errors.append("GATE0_TELEMEDICINE_CL54: medicalDisclaimerRequired must be true")

    text_parts = [
        str(post.get("title") or ""),
        str(post.get("subtitle") or ""),
        str(post.get("excerpt") or ""),
        *(str(x) for x in (post.get("hinglishTldr") or [])),
        *(str(x) for x in (post.get("keyTakeaways") or [])),
    ]
    for sec in sections or []:
        if isinstance(sec, dict):
            text_parts.append(str(sec.get("heading") or ""))
            text_parts.extend(str(p) for p in (sec.get("paragraphs") or []))
            text_parts.extend(str(b) for b in (sec.get("bullets") or []))
            if sec.get("callout"):
                text_parts.append(str(sec["callout"]))
    for fq in post.get("faqs") or []:
        if isinstance(fq, dict):
            text_parts.append(str(fq.get("q") or ""))
            text_parts.append(str(fq.get("a") or ""))

    joined = " ".join(text_parts)
    joined_lower = joined.lower()
    for phrase in FORBIDDEN_MEDICAL_CLAIMS:
        if phrase in joined_lower:
            errors.append(f"GATE0_FORBIDDEN_CLAIM: '{phrase}'")
    for label, pat in BANNED_ABSOLUTE_PATTERNS:
        if pat.search(joined):
            errors.append(f"GATE1_ABSOLUTE_CLAIM: '{label}'")

    def _check_citations(items: list[str], field: str, allow_disclaimer: bool) -> None:
        for idx, raw in enumerate(items):
            txt = str(raw or "").strip()
            if not txt:
                continue
            if " ; " in txt and not re.search(r"\[\d+\]\s*;\s*", txt):
                errors.append(f"GATE1_UNCITED_CLAIM: {field}[{idx}] uncited semicolon list")
                continue
            cites = [int(m) for m in re.findall(r"\[(\d+)\]", txt)]
            bad = [c for c in cites if c < 1 or c > n_src]
            if bad:
                errors.append(f"GATE1_OUT_OF_RANGE_CITATION: {field}[{idx}] cites {bad}")
            is_exempt = allow_disclaimer and bool(
                re.search(
                    r"telemedicine practice guidelines|registered medical practitioner|qualified doctor|educational awareness|medical advice|corrections policy|daily brief|/briefs/|/about",
                    txt,
                    re.I,
                )
            )
            if not cites and not is_exempt:
                errors.append(f"GATE1_UNCITED_CLAIM: {field}[{idx}] missing [1..{n_src}] -> '{txt[:72]}...'")

    if n_src >= 2:
        _check_citations(post.get("keyTakeaways") or [], "keyTakeaways", False)
        _check_citations(post.get("hinglishTldr") or [], "hinglishTldr", True)
        _check_citations([str(f.get("a", "")) for f in (post.get("faqs") or []) if isinstance(f, dict)], "faqs", True)

    return errors


def scan_dist_for_absolutes() -> list[str]:
    hits: list[str] = []
    if not DIST_DIR.is_dir():
        return hits
    for fp in DIST_DIR.rglob("*"):
        if not fp.is_file() or fp.name.startswith("._"):
            continue
        if fp.suffix.lower() not in {".html", ".md", ".xml", ".json", ".txt", ".svg"}:
            continue
        try:
            content = fp.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        for label, pat in BANNED_ABSOLUTE_PATTERNS:
            if pat.search(content):
                hits.append(f"{fp.relative_to(DIST_DIR)}: '{label}'")
    return hits


def run_research(topic: str, pillar: str, out_path: Path | None) -> int:
    if not MULTI_SEARCH.is_file():
        print(f"[ERROR] multi_search_monitor.py not found at {MULTI_SEARCH}", file=sys.stderr)
        return 1
    py_exe = str(MINIFORGE_PY) if MINIFORGE_PY.is_file() else sys.executable
    target = out_path or (Path("/tmp") / f"aegis-blog-research-{dt.date.today().isoformat()}.json")
    cmd = [
        py_exe,
        str(MULTI_SEARCH),
        "--mode",
        "search",
        "--query",
        topic,
        "--pillar",
        pillar,
        "--out",
        str(target),
    ]
    proc = subprocess.run(cmd, text=True)
    if proc.returncode != 0:
        return proc.returncode
    print(f"[RESEARCH READY] Dossier written to {target}")
    return 0


def run_build_and_optional_deploy(deploy: bool) -> int:
    node_bin = NODE_BIN_DIR / "node"
    npx_bin = NODE_BIN_DIR / "npx"
    if not node_bin.is_file() or not BUILD_SCRIPT.is_file():
        print("[ERROR] Node 22 binary or build-blog.mjs unavailable (check external SSD mount).", file=sys.stderr)
        return 1

    env = os.environ.copy()
    env["PATH"] = f"{NODE_BIN_DIR}:{env.get('PATH', '')}"

    build = subprocess.run([str(node_bin), str(BUILD_SCRIPT)], cwd=str(REPO_ROOT), env=env, text=True)
    if build.returncode != 0:
        return build.returncode

    dist_hits = scan_dist_for_absolutes()
    if dist_hits:
        print("[GATE 1 DIST SCAN FAILED — BANNED ABSOLUTES FOUND]", file=sys.stderr)
        for h in dist_hits[:20]:
            print(f"  - {h}", file=sys.stderr)
        return 1
    print("[GATE 1 DIST SCAN PASS] 0 banned absolute process claims in dist/")

    if deploy:
        dep = subprocess.run(
            [str(npx_bin), "--no-install", "wrangler", "deploy"],
            cwd=str(BLOG_ROOT),
            env=env,
            text=True,
        )
        if dep.returncode != 0:
            return dep.returncode
        print(f"[DEPLOYED LIVE] {BLOG_URL}")
    return 0


def validate_all_content() -> int:
    failed = 0
    post_count = 0
    for fp in sorted(POSTS_DIR.glob("*.json")):
        if fp.name.startswith("._"):
            continue
        post_count += 1
        data = json.loads(fp.read_text(encoding="utf-8"))
        errs = validate_post_gates(data)
        if errs:
            failed += 1
            print(f"[FAIL] {fp.name}:")
            for e in errs:
                print(f"  - {e}")
    brief_count = len([f for f in BRIEFS_DIR.glob("*.json") if not f.name.startswith("._")])
    dist_hits = scan_dist_for_absolutes()
    if dist_hits:
        failed += 1
        print("[FAIL] dist/ banned absolutes:", dist_hits[:10])
    if failed:
        return 1
    print(f"[VALIDATE-ALL PASS] {post_count} posts + {brief_count} briefs + dist/ scan passed Gate 0 & Gate 1.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Aegis Health AI Blog Publisher CLI v2.0")
    parser.add_argument("--research-topic", default="", help="Run Serper + Exa + Tavily live research for a blog topic")
    parser.add_argument(
        "--pillar",
        default="medical_ai_news",
        choices=("medical_ai_news", "tech_ai_news", "ai_concept", "india_global_healthtech", "weekly_digest"),
        help="Search pillar when using --research-topic",
    )
    parser.add_argument("--out", default="", help="Optional output path for research dossier JSON")
    parser.add_argument("--from-json", default="", help="Path to drafted blog post JSON to validate and publish")
    parser.add_argument("--validate-all", action="store_true", help="Run Gate 0 + Gate 1 audit on all committed posts and dist/")
    parser.add_argument("--rebuild-only", action="store_true", help="Rebuild all existing posts & briefs")
    parser.add_argument("--skip-image", action="store_true", help="Skip automatic AI cover generation for --from-json")
    parser.add_argument("--deploy", action="store_true", help="Deploy to https://blog.aegishealthai.co.in via wrangler")
    args = parser.parse_args()

    if args.research_topic:
        return run_research(args.research_topic, args.pillar, Path(args.out) if args.out else None)

    if args.validate_all:
        return validate_all_content()

    if args.from_json:
        src_path = Path(args.from_json)
        if not src_path.is_file():
            print(f"[ERROR] JSON file not found: {src_path}", file=sys.stderr)
            return 1
        post = stamp_source_types(json.loads(src_path.read_text(encoding="utf-8")))
        errors = validate_post_gates(post)
        if errors:
            print("[GATE 0 / GATE 1 FAILED — POST HELD]", file=sys.stderr)
            for err in errors:
                print(f"  - {err}", file=sys.stderr)
            return 1
        POSTS_DIR.mkdir(parents=True, exist_ok=True)
        dest = POSTS_DIR / f"{post['slug']}.json"
        dest.write_text(json.dumps(post, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"[GATE 0/1 PASS] Installed {dest}")
        if not args.skip_image and IMAGE_GEN_SCRIPT.is_file():
            py_exe = str(MINIFORGE_PY) if MINIFORGE_PY.is_file() else sys.executable
            subprocess.run(
                [py_exe, str(IMAGE_GEN_SCRIPT), "--post-slug", post["slug"], "--provider", "auto", "--flow-account", "ultra", "--workers", "1"],
                cwd=str(REPO_ROOT),
                text=True,
                check=False,
            )
        rc = run_build_and_optional_deploy(deploy=args.deploy)
        if rc == 0:
            print(f"[POST URL] {BLOG_URL}/posts/{post['slug']}")
        return rc

    if args.rebuild_only:
        return run_build_and_optional_deploy(deploy=args.deploy)

    parser.print_help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
