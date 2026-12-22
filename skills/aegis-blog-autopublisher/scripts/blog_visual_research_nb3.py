#!/usr/bin/env python3
"""
Aegis Health AI — Blog Visual Research & Nano Banana 3 Asset Installer.

Supports the daily 3:15 PM IST `aegis-blog-visual-nb3` automation:
  1. --list-pending            Find newest un-upgraded posts/briefs against ledger.
  2. --inspect-sources <id>    Fetch cited https:// primary URLs and extract visual metadata
                               (og:image, twitter:image, <figure>/<figcaption>, non-icon <img>,
                               headings) into state/visual_research/<id>.json.
  3. --install-cover <slug>    Auto-trim letterbox bars, center-fit 1200x675 WebP+JPG cover.
  4. --install-brief <date>    Auto-trim letterbox bars, center-fit 1200x675 WebP+JPG brief cover.
  5. --install-document-visual <slug>
                               Install 1200x675 WebP inline visual reconstruction into
                               assets/figures/<slug>-doc.webp and update post.documentVisual.
  6. --mark-upgraded <id>      Atomically record completion in state/visual_upgrade_ledger.json.
"""

from __future__ import annotations

import argparse
import gzip
import html
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

BLOG_ROOT = Path(
    os.environ.get("AEGIS_BLOG_ROOT", os.path.abspath("./workers/aegishealthai-blog"))
)
POSTS_DIR = BLOG_ROOT / "content" / "posts"
BRIEFS_DIR = BLOG_ROOT / "content" / "briefs"
COVERS_DIR = BLOG_ROOT / "assets" / "covers"
FIGURES_DIR = BLOG_ROOT / "assets" / "figures"
STATE_DIR = BLOG_ROOT / "state"
LEDGER_PATH = STATE_DIR / "visual_upgrade_ledger.json"
RESEARCH_DIR = STATE_DIR / "visual_research"

TARGET_WIDTH = 1200
TARGET_HEIGHT = 675
MAX_FETCH_BYTES = 2 * 1024 * 1024
DEFAULT_TIMEOUT_SECONDS = 12

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36 AegisEditorialResearch/1.0"
)

SKIP_IMG_TOKENS = (
    "logo",
    "avatar",
    "icon",
    "pixel",
    "tracking",
    "tracker",
    "sprite",
    "emoji",
    "badge",
    "favicon",
    "1x1",
    "blank.gif",
    "spacer",
    "data:image/",
    ".svg",
)

BANNED_CLAIMS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("zero hallucination", re.compile(r"\bzero[- ]hallucination\b", re.IGNORECASE)),
    ("never publishes", re.compile(r"\bnever publishes\b", re.IGNORECASE)),
    ("100% private", re.compile(r"\b100%\s*private\b", re.IGNORECASE)),
    ("100% grounded", re.compile(r"\b100%\s*grounded\b", re.IGNORECASE)),
    ("100% verified", re.compile(r"\b100%\s*verified\b", re.IGNORECASE)),
    ("100% ledger", re.compile(r"\b100%\s*ledger", re.IGNORECASE)),
    ("every claim grounded", re.compile(r"\bevery claim\b[^.]{0,60}\bgrounded\b", re.IGNORECASE)),
    ("Dr. Meera", re.compile(r"\bdr\.?\s*meera\b", re.IGNORECASE)),
)


def is_ignored_file(path: Path) -> bool:
    name = path.name
    return name.startswith("._") or name == ".DS_Store"


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def atomic_write_json(target: Path, payload: Any) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{target.name}.", suffix=".tmp", dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2, ensure_ascii=False)
            fh.write("\n")
        os.replace(tmp_name, target)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def load_ledger() -> dict[str, Any]:
    if not LEDGER_PATH.exists():
        return {"version": 1, "upgraded": {}}
    try:
        data = json.loads(LEDGER_PATH.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("upgraded"), dict):
            return data
    except (json.JSONDecodeError, OSError):
        pass
    return {"version": 1, "upgraded": {}}


def clean_whitespace(text: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(text or "")).strip()


def normalize_url(raw_url: str, base_url: str) -> str:
    val = (raw_url or "").strip()
    if not val or val.startswith("data:") or val.startswith("javascript:"):
        return ""
    joined = urllib.parse.urljoin(base_url, val)
    parsed = urllib.parse.urlparse(joined)
    if parsed.scheme not in ("http", "https"):
        return ""
    return joined


def is_meaningful_image_url(url: str, alt: str) -> bool:
    if not url:
        return False
    low_url = url.lower()
    low_alt = alt.lower()
    if any(tok in low_url for tok in SKIP_IMG_TOKENS):
        return False
    if len(alt.strip()) >= 12:
        return True
    if any(ext in low_url for ext in (".jpg", ".jpeg", ".png", ".webp")) and not any(
        hint in low_alt for hint in ("logo", "icon", "avatar")
    ):
        return True
    return False


class SourceVisualHTMLParser(HTMLParser):
    """Extracts visual metadata, figures, meaningful images, and headings from HTML."""

    def __init__(self, base_url: str) -> None:
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.title_parts: list[str] = []
        self.in_title = False
        self.meta: dict[str, str] = {}
        self.headings: list[dict[str, str]] = []
        self._heading_tag: str | None = None
        self._heading_buf: list[str] = []
        self.figures: list[dict[str, Any]] = []
        self._in_figure = False
        self._fig_imgs: list[dict[str, str]] = []
        self._fig_caption_buf: list[str] = []
        self._in_figcaption = False
        self.images: list[dict[str, str]] = []
        self._seen_img_urls: set[str] = set()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs if k}

        if t == "title":
            self.in_title = True
        elif t == "meta":
            key = (attr_map.get("property") or attr_map.get("name") or "").lower().strip()
            content = clean_whitespace(attr_map.get("content", ""))
            if key in ("description", "og:title", "og:description", "og:image", "twitter:image"):
                if content and key not in self.meta:
                    if key in ("og:image", "twitter:image"):
                        norm = normalize_url(content, self.base_url)
                        if norm:
                            self.meta[key] = norm
                    else:
                        self.meta[key] = content[:500]
        elif t in ("h1", "h2", "h3") and len(self.headings) < 10:
            self._heading_tag = t
            self._heading_buf = []
        elif t == "figure":
            self._in_figure = True
            self._fig_imgs = []
            self._fig_caption_buf = []
        elif t == "figcaption" and self._in_figure:
            self._in_figcaption = True
        elif t == "img":
            src_raw = (
                attr_map.get("src")
                or attr_map.get("data-src")
                or attr_map.get("data-original")
                or ""
            )
            img_url = normalize_url(src_raw, self.base_url)
            alt = clean_whitespace(attr_map.get("alt", ""))[:280]
            if self._in_figure and img_url:
                self._fig_imgs.append({"src": img_url, "alt": alt})
            if (
                len(self.images) < 8
                and img_url not in self._seen_img_urls
                and is_meaningful_image_url(img_url, alt)
            ):
                self._seen_img_urls.add(img_url)
                self.images.append({"src": img_url, "alt": alt})

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "title":
            self.in_title = False
        elif t == self._heading_tag and self._heading_tag:
            text = clean_whitespace("".join(self._heading_buf))
            if text and len(self.headings) < 10:
                self.headings.append({"tag": self._heading_tag, "text": text[:220]})
            self._heading_tag = None
            self._heading_buf = []
        elif t == "figcaption":
            self._in_figcaption = False
        elif t == "figure" and self._in_figure:
            caption = clean_whitespace("".join(self._fig_caption_buf))[:500]
            if self._fig_imgs or caption:
                self.figures.append({"images": self._fig_imgs[:4], "caption": caption})
            self._in_figure = False
            self._in_figcaption = False
            self._fig_imgs = []
            self._fig_caption_buf = []

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        if self._heading_tag:
            self._heading_buf.append(data)
        if self._in_figcaption:
            self._fig_caption_buf.append(data)

    def to_dict(self) -> dict[str, Any]:
        return {
            "page_title": clean_whitespace("".join(self.title_parts))[:260],
            "meta": self.meta,
            "headings": self.headings[:10],
            "figures": self.figures[:8],
            "images": self.images[:8],
        }


def fetch_source_visual_info(url: str, timeout: int = DEFAULT_TIMEOUT_SECONDS) -> dict[str, Any]:
    result: dict[str, Any] = {
        "url": url,
        "status": "pending",
        "http_status": None,
        "content_type": None,
        "page_title": "",
        "meta": {},
        "headings": [],
        "figures": [],
        "images": [],
        "error": None,
    }
    if not url.startswith("https://"):
        result["status"] = "skipped_non_https"
        result["error"] = "Only https:// URLs are inspected."
        return result

    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, identity",
        },
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status_code = getattr(resp, "status", 200)
            content_type = resp.headers.get("Content-Type", "")
            result["http_status"] = status_code
            result["content_type"] = content_type
            raw = resp.read(MAX_FETCH_BYTES + 1)
            if resp.headers.get("Content-Encoding", "").lower() == "gzip":
                try:
                    raw = gzip.decompress(raw[:MAX_FETCH_BYTES])
                except OSError:
                    pass
            if len(raw) > MAX_FETCH_BYTES:
                raw = raw[:MAX_FETCH_BYTES]

            if "pdf" in content_type.lower():
                result["status"] = "pdf_document"
                result["error"] = "PDF binary; supplement visual inspection via search_web."
                return result
            if "html" not in content_type.lower() and "xml" not in content_type.lower() and content_type:
                result["status"] = "non_html"
                result["error"] = f"Skipped non-HTML Content-Type: {content_type}"
                return result

            charset = resp.headers.get_content_charset() or "utf-8"
            try:
                text = raw.decode(charset, errors="replace")
            except LookupError:
                text = raw.decode("utf-8", errors="replace")

            parser = SourceVisualHTMLParser(resp.geturl() or url)
            parser.feed(text)
            parser.close()
            parsed = parser.to_dict()
            result.update(parsed)
            result["final_url"] = resp.geturl() or url
            result["status"] = "ok"
            return result
    except urllib.error.HTTPError as exc:
        result["status"] = "blocked_or_error"
        result["http_status"] = exc.code
        result["error"] = f"HTTP {exc.code}: {exc.reason}"
        return result
    except urllib.error.URLError as exc:
        result["status"] = "blocked_or_error"
        result["error"] = f"URLError: {exc.reason}"
        return result
    except Exception as exc:  # noqa: BLE001
        result["status"] = "blocked_or_error"
        result["error"] = f"{type(exc).__name__}: {exc}"
        return result


def auto_trim_dark_bars(img: Image.Image, threshold: int = 14, max_trim_ratio: float = 0.18) -> Image.Image:
    """Trim near-black letterbox/pillarbox bars, capped to 18% per edge to protect dark art."""
    rgb = img.convert("RGB")
    w, h = rgb.size
    if w < 100 or h < 100:
        return rgb

    gray = rgb.convert("L")
    pixels = gray.load()
    if pixels is None:
        return rgb

    max_x_trim = int(w * max_trim_ratio)
    max_y_trim = int(h * max_trim_ratio)

    def row_is_black(y: int) -> bool:
        step = max(1, w // 120)
        return all(int(pixels[x, y]) < threshold for x in range(0, w, step))

    def col_is_black(x: int) -> bool:
        step = max(1, h // 120)
        return all(int(pixels[x, y]) < threshold for y in range(0, h, step))

    top = 0
    while top < max_y_trim and row_is_black(top):
        top += 1

    bottom = h - 1
    while (h - 1 - bottom) < max_y_trim and bottom > top + 64 and row_is_black(bottom):
        bottom -= 1

    left = 0
    while left < max_x_trim and col_is_black(left):
        left += 1

    right = w - 1
    while (w - 1 - right) < max_x_trim and right > left + 64 and col_is_black(right):
        right -= 1

    if left == 0 and top == 0 and right == w - 1 and bottom == h - 1:
        return rgb
    return rgb.crop((left, top, right + 1, bottom + 1))


def fit_16x9(src_path: Path, width: int = TARGET_WIDTH, height: int = TARGET_HEIGHT) -> Image.Image:
    if not src_path.exists():
        raise FileNotFoundError(f"Source image not found: {src_path}")
    with Image.open(src_path) as raw_img:
        transposed = ImageOps.exif_transpose(raw_img)
        trimmed = auto_trim_dark_bars(transposed)
        fitted = ImageOps.fit(
            trimmed,
            (width, height),
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.5),
        )
        return fitted.convert("RGB")


def save_cover_pair(img: Image.Image, base_stem: str) -> dict[str, Any]:
    COVERS_DIR.mkdir(parents=True, exist_ok=True)
    webp_path = COVERS_DIR / f"{base_stem}.webp"
    jpg_path = COVERS_DIR / f"{base_stem}.jpg"
    img.save(webp_path, format="WEBP", quality=86, method=6)
    img.save(jpg_path, format="JPEG", quality=88, optimize=True, progressive=True)
    return {
        "webp": str(webp_path),
        "webp_bytes": webp_path.stat().st_size,
        "jpg": str(jpg_path),
        "jpg_bytes": jpg_path.stat().st_size,
        "width": img.width,
        "height": img.height,
    }


def validate_no_banned_claims(text: str, field_name: str) -> None:
    for label, pattern in BANNED_CLAIMS:
        if pattern.search(text):
            raise ValueError(
                f"Banned claim/name '{label}' detected in {field_name}. "
                "Use accurate 3-layer source audit wording and 'Meera (Aegis AI Guide)'."
            )


def cmd_list_pending(limit: int, kind_filter: str) -> None:
    ledger = load_ledger()
    upgraded = ledger.get("upgraded", {})
    items: list[dict[str, Any]] = []

    if kind_filter in ("all", "post") and POSTS_DIR.exists():
        for path in sorted(POSTS_DIR.glob("*.json")):
            if is_ignored_file(path):
                continue
            try:
                post = json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                continue
            slug = str(post.get("slug") or path.stem)
            if upgraded.get(slug, {}).get("status") == "upgraded":
                continue
            sources = post.get("sources") if isinstance(post.get("sources"), list) else []
            items.append(
                {
                    "kind": "post",
                    "id": slug,
                    "date": str(post.get("publishedAt") or ""),
                    "title": str(post.get("title") or ""),
                    "category": str(post.get("category") or ""),
                    "source_count": len(sources),
                    "cover_exists": (COVERS_DIR / f"{slug}.webp").exists(),
                    "has_document_visual": bool(post.get("documentVisual")),
                    "top_sources": [
                        str(s.get("url")) for s in sources[:3] if isinstance(s, dict) and s.get("url")
                    ],
                }
            )

    if kind_filter in ("all", "brief") and BRIEFS_DIR.exists():
        for path in sorted(BRIEFS_DIR.glob("*.json")):
            if is_ignored_file(path):
                continue
            try:
                brief = json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                continue
            date_iso = str(brief.get("date_iso") or path.stem)
            brief_id = f"brief-{date_iso}"
            if upgraded.get(brief_id, {}).get("status") == "upgraded":
                continue
            sources = brief.get("sources") if isinstance(brief.get("sources"), list) else []
            items.append(
                {
                    "kind": "brief",
                    "id": brief_id,
                    "date": date_iso,
                    "title": str(brief.get("title") or f"Daily Brief {date_iso}"),
                    "category": "daily-brief",
                    "source_count": len(sources),
                    "cover_exists": (COVERS_DIR / f"brief-{date_iso}.webp").exists(),
                    "has_document_visual": False,
                    "top_sources": [
                        str(s.get("url")) for s in sources[:3] if isinstance(s, dict) and s.get("url")
                    ],
                }
            )

    items.sort(key=lambda x: (x["date"], 1 if x["kind"] == "post" else 0, x["id"]), reverse=True)
    print(json.dumps(items[: max(0, limit)], indent=2, ensure_ascii=False))


def cmd_inspect_sources(target_id: str, kind: str, max_urls: int) -> None:
    if kind == "brief":
        date_iso = target_id.removeprefix("brief-")
        content_path = BRIEFS_DIR / f"{date_iso}.json"
        research_key = f"brief-{date_iso}"
    else:
        content_path = POSTS_DIR / f"{target_id}.json"
        research_key = target_id

    if not content_path.exists():
        raise FileNotFoundError(f"Content JSON not found: {content_path}")

    doc = json.loads(content_path.read_text(encoding="utf-8"))
    raw_sources = doc.get("sources") if isinstance(doc.get("sources"), list) else []
    urls_to_check: list[dict[str, Any]] = []
    for idx, src in enumerate(raw_sources, start=1):
        if not isinstance(src, dict):
            continue
        url = str(src.get("url") or "").strip()
        if url.startswith("https://"):
            urls_to_check.append(
                {
                    "index": idx,
                    "title": str(src.get("title") or ""),
                    "publisher": str(src.get("publisher") or ""),
                    "url": url,
                }
            )
        if len(urls_to_check) >= max(1, max_urls):
            break

    inspections: list[dict[str, Any]] = []
    ok_count = 0
    blocked_count = 0
    for item in urls_to_check:
        info = fetch_source_visual_info(item["url"])
        info["source_index"] = item["index"]
        info["source_title"] = item["title"]
        info["publisher"] = item["publisher"]
        inspections.append(info)
        if info["status"] == "ok":
            ok_count += 1
        else:
            blocked_count += 1

    dossier = {
        "id": research_key,
        "kind": kind,
        "inspected_at": utc_now_iso(),
        "title": str(doc.get("title") or ""),
        "subtitle_or_excerpt": str(doc.get("subtitle") or doc.get("excerpt") or ""),
        "category": "daily-brief" if kind == "brief" else str(doc.get("category") or ""),
        "total_sources_in_article": len(raw_sources),
        "sources_inspected": len(inspections),
        "ok_count": ok_count,
        "blocked_or_error_count": blocked_count,
        "sources": inspections,
    }
    dossier_path = RESEARCH_DIR / f"{research_key}.json"
    atomic_write_json(dossier_path, dossier)

    summary = {
        "id": research_key,
        "kind": kind,
        "dossier_path": str(dossier_path),
        "sources_inspected": len(inspections),
        "ok_count": ok_count,
        "blocked_or_error_count": blocked_count,
        "highlights": [
            {
                "source_index": s["source_index"],
                "url": s["url"],
                "status": s["status"],
                "og_image": s.get("meta", {}).get("og:image"),
                "figure_count": len(s.get("figures", [])),
                "image_count": len(s.get("images", [])),
                "heading_sample": [h["text"] for h in s.get("headings", [])[:3]],
                "error": s.get("error"),
            }
            for s in inspections
        ],
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))


def cmd_install_cover(slug: str, src_path: Path) -> None:
    post_path = POSTS_DIR / f"{slug}.json"
    if not post_path.exists():
        raise FileNotFoundError(f"Post JSON not found for slug '{slug}': {post_path}")
    fitted = fit_16x9(src_path)
    saved = save_cover_pair(fitted, slug)
    print(json.dumps({"status": "installed_cover", "slug": slug, **saved}, indent=2))


def cmd_install_brief(date_iso: str, src_path: Path) -> None:
    clean_date = date_iso.removeprefix("brief-")
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", clean_date):
        raise ValueError(f"Brief date must be YYYY-MM-DD (got '{date_iso}')")
    brief_path = BRIEFS_DIR / f"{clean_date}.json"
    if not brief_path.exists():
        raise FileNotFoundError(f"Brief JSON not found for date '{clean_date}': {brief_path}")
    fitted = fit_16x9(src_path)
    saved = save_cover_pair(fitted, f"brief-{clean_date}")
    print(json.dumps({"status": "installed_brief_cover", "id": f"brief-{clean_date}", **saved}, indent=2))


def cmd_install_document_visual(
    slug: str,
    src_path: Path,
    kicker: str,
    title: str,
    caption: str,
    alt: str | None,
    source_index: int,
) -> None:
    post_path = POSTS_DIR / f"{slug}.json"
    if not post_path.exists():
        raise FileNotFoundError(f"Post JSON not found for slug '{slug}': {post_path}")

    post = json.loads(post_path.read_text(encoding="utf-8"))
    sources = post.get("sources") if isinstance(post.get("sources"), list) else []
    if source_index < 1 or source_index > len(sources):
        raise ValueError(
            f"--source-index {source_index} out of bounds for post '{slug}' (1..{len(sources)})"
        )

    final_kicker = clean_whitespace(kicker)
    final_title = clean_whitespace(title)
    final_caption = clean_whitespace(caption)
    final_alt = clean_whitespace(alt) if alt else f"Editorial visual reconstruction: {final_title}"

    if not final_caption:
        final_caption = (
            f"Editorial visual reconstruction inspired by cited source documentation [{source_index}]."
        )
    elif f"[{source_index}]" not in final_caption and not re.search(r"\[\d+\]", final_caption):
        final_caption = f"{final_caption.rstrip('.')} [{source_index}]."

    for name, val in (
        ("kicker", final_kicker),
        ("title", final_title),
        ("caption", final_caption),
        ("alt", final_alt),
    ):
        validate_no_banned_claims(val, name)

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    out_path = FIGURES_DIR / f"{slug}-doc.webp"
    fitted = fit_16x9(src_path)
    fitted.save(out_path, format="WEBP", quality=86, method=6)

    post["documentVisual"] = {
        "image": f"/assets/figures/{slug}-doc.webp",
        "kicker": final_kicker,
        "title": final_title,
        "alt": final_alt,
        "caption": final_caption,
        "sourceIndex": source_index,
    }
    atomic_write_json(post_path, post)
    print(
        json.dumps(
            {
                "status": "installed_document_visual",
                "slug": slug,
                "image_path": str(out_path),
                "bytes": out_path.stat().st_size,
                "width": fitted.width,
                "height": fitted.height,
                "documentVisual": post["documentVisual"],
            },
            indent=2,
            ensure_ascii=False,
        )
    )


def cmd_mark_upgraded(
    target_id: str,
    kind: str,
    prompt_summary: str,
    qa_notes: str,
    has_document_visual: bool,
    sources_inspected: int,
) -> None:
    ledger = load_ledger()
    normalized_id = f"brief-{target_id.removeprefix('brief-')}" if kind == "brief" else target_id
    ledger["upgraded"][normalized_id] = {
        "status": "upgraded",
        "kind": kind,
        "engine": "nano-banana-3",
        "upgraded_at": utc_now_iso(),
        "has_document_visual": bool(has_document_visual),
        "sources_inspected": int(sources_inspected),
        "prompt_summary": clean_whitespace(prompt_summary)[:600],
        "qa_notes": clean_whitespace(qa_notes)[:600],
    }
    ledger["updated_at"] = utc_now_iso()
    atomic_write_json(LEDGER_PATH, ledger)
    print(
        json.dumps(
            {
                "status": "marked_upgraded",
                "id": normalized_id,
                "ledger_path": str(LEDGER_PATH),
                "entry": ledger["upgraded"][normalized_id],
            },
            indent=2,
            ensure_ascii=False,
        )
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Aegis Health AI Blog Visual Research & Nano Banana 3 Asset Studio"
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--list-pending", action="store_true", help="List un-upgraded posts/briefs")
    group.add_argument("--inspect-sources", metavar="ID", help="Inspect cited source URLs for visuals")
    group.add_argument("--install-cover", metavar="SLUG", help="Install 1200x675 WebP+JPG post cover")
    group.add_argument("--install-brief", metavar="DATE", help="Install 1200x675 WebP+JPG brief cover")
    group.add_argument(
        "--install-document-visual",
        metavar="SLUG",
        help="Install 1200x675 WebP inline visual reconstruction and update post.documentVisual",
    )
    group.add_argument("--mark-upgraded", metavar="ID", help="Record item as upgraded in ledger")

    parser.add_argument("--limit", type=int, default=4, help="Max pending items to return")
    parser.add_argument(
        "--kind",
        choices=("all", "post", "brief"),
        default="post",
        help="Content kind (all only valid with --list-pending)",
    )
    parser.add_argument("--max-urls", type=int, default=5, help="Max cited URLs to fetch")
    parser.add_argument("--src", type=Path, help="Source image path for install commands")
    parser.add_argument("--kicker", default="SOURCE-DOCUMENT VISUAL RECONSTRUCTION")
    parser.add_argument("--title", default="")
    parser.add_argument("--caption", default="")
    parser.add_argument("--alt", default=None)
    parser.add_argument("--source-index", type=int, default=1)
    parser.add_argument("--prompt-summary", default="")
    parser.add_argument("--qa-notes", default="")
    parser.add_argument("--has-document-visual", action="store_true")
    parser.add_argument("--sources-inspected", type=int, default=0)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    try:
        if args.list_pending:
            kind_filter = args.kind if "--kind" in sys.argv else "all"
            cmd_list_pending(args.limit, kind_filter)
        elif args.inspect_sources:
            if args.kind == "all":
                raise ValueError("--kind must be 'post' or 'brief' for --inspect-sources")
            inferred_kind = "brief" if args.inspect_sources.startswith("brief-") else args.kind
            cmd_inspect_sources(args.inspect_sources, inferred_kind, args.max_urls)
        elif args.install_cover:
            if not args.src:
                raise ValueError("--src is required with --install-cover")
            cmd_install_cover(args.install_cover, args.src)
        elif args.install_brief:
            if not args.src:
                raise ValueError("--src is required with --install-brief")
            cmd_install_brief(args.install_brief, args.src)
        elif args.install_document_visual:
            if not args.src:
                raise ValueError("--src is required with --install-document-visual")
            if not args.title:
                raise ValueError("--title is required with --install-document-visual")
            cmd_install_document_visual(
                args.install_document_visual,
                args.src,
                args.kicker,
                args.title,
                args.caption,
                args.alt,
                args.source_index,
            )
        elif args.mark_upgraded:
            if args.kind == "all":
                raise ValueError("--kind must be 'post' or 'brief' for --mark-upgraded")
            inferred_kind = "brief" if args.mark_upgraded.startswith("brief-") else args.kind
            cmd_mark_upgraded(
                args.mark_upgraded,
                inferred_kind,
                args.prompt_summary,
                args.qa_notes,
                args.has_document_visual,
                args.sources_inspected,
            )
        return 0
    except Exception as exc:  # noqa: BLE001
        print(json.dumps({"error": f"{type(exc).__name__}: {exc}"}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
