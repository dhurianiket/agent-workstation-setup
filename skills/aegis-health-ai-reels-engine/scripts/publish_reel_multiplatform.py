#!/usr/bin/env python3
"""
Aegis Health AI — Multi-Platform Daily & Batch Reels Publisher (v2.0, 100% Local-First!)

Publishes finished 1080x1920 MP4 Reels + custom 9:16 thumbnails + rich Hinglish captions & hashtags
directly from local disk (DEOYANI SSD) with ZERO external cloud storage bucket required:
  1. Staging finished 1080x1920 MP4 + cover thumbnail + captions into `ready_to_publish/<run_id>/`
  2. Facebook Page Reels: Official 3-phase `video_reels` binary upload via `rupload.facebook.com`
     + custom thumbnail attachment via `POST /{video_id}/thumbnails` (`is_preferred=true`)
  3. Instagram Reels: Official `upload_type=resumable` binary upload via `rupload.facebook.com/ig-api-upload`
     + custom 9:16 cover (`cover_url`) sourced directly from Meta's own unpublished Page photo CDN
     (temporary=true, published=false — zero external bucket, zero FB timeline clutter)
  4. YouTube Shorts: Resumable upload via YouTube Data API v3 (optional)
  5. Idempotent ledger & bundle tracking (`state/content_ledger.json` + `publish_bundle.json`)
     so re-runs never double-post an already published platform.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional, Tuple

import requests

STUDIO_ROOT = os.environ.get(
    "AEGIS_REELS_STUDIO",
    os.path.abspath("./aegis-reels-studio"),
)
AEGIS_REPO = os.environ.get(
    "AEGIS_HEALTH_REPO",
    os.path.abspath("./aegis-health-ai"),
)
LEDGER_PATH = os.path.join(STUDIO_ROOT, "state", "content_ledger.json")
READY_DIR = os.path.join(STUDIO_ROOT, "ready_to_publish")
FFMPEG_BIN = os.environ.get("FFMPEG_BIN") or shutil.which("ffmpeg") or (os.path.expanduser("~/.miniforge_ssd_link/bin/ffmpeg") if os.path.exists(os.path.expanduser("~/.miniforge_ssd_link/bin/ffmpeg")) else "ffmpeg")

GRAPH_API_VERSION = "v21.0"
GRAPH_BASE_URL = f"https://graph.facebook.com/{GRAPH_API_VERSION}"

# Targeted topic hashtags appended cleanly (deduplicated) to boost IG/FB discovery
TOPIC_HASHTAGS_BY_SLUG: Dict[str, List[str]] = {
    "agentic-ai-made-easy": ["AIExplained", "AutonomousAI"],
    "oral-glp1-diabetes-pill-explained": ["Type2Diabetes", "MedicalAI"],
    "aegis-blood-report-3d-twin-10-languages": ["3DHealthTwin", "IndianHealthcare"],
    "aegis-10-ai-guides-zero-data-sale": ["PatientPrivacy", "SmartHealthcare"],
    "mcp-ai-usb-c-port": ["MCP", "ModelContextProtocol", "AIAgents"],
    "rag-open-book-ai": ["RAG", "AIHallucination", "LLM"],
    "thinking-ai-test-time-compute": ["ReasoningAI", "TestTimeCompute", "AIModels"],
    "multimodal-vlm-medical-ai": ["MultimodalAI", "MedicalImaging", "LabReports"],
    "lora-specialist-ai-explained": ["LoRA", "FineTuning", "OpenSourceAI"],
    "medgemma-2-open-medical-ai": ["MedGemma", "GoogleHealth", "OpenMedicalAI"],
    "openclaw-trending-github-repo": ["OpenClaw", "GitHubTrending", "AIAgents"],
    "ollama-offline-private-ai": ["Ollama", "LocalAI", "PrivateAI"],
    "bionemo-ai-drug-discovery-agents": ["NVIDIABioNeMo", "DrugDiscovery", "BiotechAI"],
    "fda-1000-ai-medical-devices": ["FDAApproved", "ClinicalAI", "DigitalHealth"],
    "grail-galleri-fda-pma": ["LiquidBiopsy", "CancerScreening", "AIInHealthcare", "ClinicalAI"],
    "freefall-macos-ai-agent": ["MacOS", "LocalAI", "MCP", "AIAutomation"],
    "decision-models-ai-routers": ["DecisionModels", "AIRouting", "NVIDIA", "DeepMind"],
    "fbi-artex-ai-cyber-0security": ["AISecurity", "CyberSecurity", "0security", "DevSecOps"],
    "aegis-3d-body-twin-lab-mapper": ["3DBodyTwin", "BloodReport", "IndianHealth"],
}

_PAGE_TOKEN_CACHE: Dict[str, str] = {}


def get_env_var(key: str, default: str = "") -> str:
    val = os.environ.get(key, "").strip()
    if val:
        return val
    for env_path in (
        os.path.expanduser("~/.config/aegis-reels/secrets.env"),
        os.path.join(STUDIO_ROOT, ".env"),
        os.path.join(AEGIS_REPO, ".env"),
        os.path.join(AEGIS_REPO, ".env.local"),
    ):
        if os.path.isfile(env_path):
            try:
                with open(env_path, "r", encoding="utf-8") as f:
                    for raw_line in f:
                        line = raw_line.strip()
                        if not line or line.startswith("#"):
                            continue
                        if line.startswith("export "):
                            line = line[len("export ") :].strip()
                        if line.startswith(f"{key}="):
                            cleaned = line.split("=", 1)[1].strip().strip('"').strip("'")
                            if cleaned:
                                return cleaned
            except OSError:
                pass
    return default


def enrich_caption(caption: str, slug: str) -> str:
    """Append 2-3 targeted topic hashtags without duplicating existing ones or exceeding IG's 2,200-char limit."""
    base = (caption or "").strip()
    extras = TOPIC_HASHTAGS_BY_SLUG.get(slug, [])
    existing_lower = {w.lower() for w in base.split() if w.startswith("#")}
    to_add = [f"#{tag}" for tag in extras if f"#{tag}".lower() not in existing_lower]
    if not to_add:
        return base[:2190]
    joined = f"{base} {' '.join(to_add)}"
    return joined[:2190]


def _check_resp(resp: requests.Response, label: str) -> Dict[str, Any]:
    try:
        data = resp.json()
    except Exception:
        data = {"raw": resp.text[:400]}
    if resp.status_code >= 400 or (isinstance(data, dict) and data.get("error")):
        err = (
            (data.get("error") or data.get("debug_info") or data)
            if isinstance(data, dict)
            else data
        )
        raise RuntimeError(f"{label} HTTP {resp.status_code}: {err}")
    return data if isinstance(data, dict) else {"data": data}


def meta_request(
    endpoint: str,
    method: str = "GET",
    data: Optional[Dict[str, Any]] = None,
    token_override: Optional[str] = None,
    timeout: int = 45,
) -> Dict[str, Any]:
    token = token_override or get_env_var("META_ACCESS_TOKEN")
    if not token:
        raise ValueError("Missing META_ACCESS_TOKEN in ~/.config/aegis-reels/secrets.env or environment")

    url = endpoint if endpoint.startswith("http") else f"{GRAPH_BASE_URL}/{endpoint}"
    headers = {"Authorization": f"Bearer {token}"}
    if method == "GET":
        resp = requests.get(url, headers=headers, params=data, timeout=timeout)
    else:
        resp = requests.post(url, headers=headers, data=data or {}, timeout=timeout)
    return _check_resp(resp, f"Meta {method} {endpoint.split('?')[0]}")


def get_page_access_token(page_id: str) -> str:
    if page_id in _PAGE_TOKEN_CACHE:
        return _PAGE_TOKEN_CACHE[page_id]
    res = meta_request(f"{page_id}", method="GET", data={"fields": "access_token"})
    ptok = str(res.get("access_token") or "").strip()
    if not ptok:
        raise RuntimeError(f"Could not obtain Page Access Token for page {page_id}.")
    _PAGE_TOKEN_CACHE[page_id] = ptok
    return ptok


def is_mp4_faststart(video_path: str) -> bool:
    """Checks whether the MP4 moov atom appears before mdat (required for smooth Meta processing)."""
    try:
        with open(video_path, "rb") as fp:
            offset = 0
            fsize = os.path.getsize(video_path)
            while offset + 8 <= fsize:
                fp.seek(offset)
                hdr = fp.read(8)
                if len(hdr) < 8:
                    break
                size, box_type = struct.unpack(">I4s", hdr)
                if box_type == b"moov":
                    return True
                if box_type == b"mdat":
                    return False
                if size == 1:
                    ext = fp.read(8)
                    if len(ext) < 8:
                        break
                    size = struct.unpack(">Q", ext)[0]
                elif size == 0:
                    break
                if size < 8:
                    break
                offset += size
    except OSError:
        return True
    return True


def prepare_faststart_video(
    video_path: str,
    max_bytes: int = 35 * 1024 * 1024,
    force_ig_norm: bool = False,
) -> Tuple[str, Optional[str]]:
    """
    Returns (path_to_upload, optional_temp_path_to_cleanup).
    Ensures MP4 has `+faststart` moov atom AND stays <= 35 MB. When `force_ig_norm=True`
    (always enabled for Instagram Reels), normalizes to H.264 Main@L4.1 yuv420p 30fps +
    44.1 kHz stereo AAC (`<= 4.0 Mbps`) so Instagram's `rupload` never rejects 48 kHz / High
    profile masters with HTTP 400 ProcessingFailedError or error code 2207076.
    """
    if not os.path.isfile(FFMPEG_BIN):
        return video_path, None
    fsize = os.path.getsize(video_path)
    needs_compress = force_ig_norm or (fsize > max_bytes)
    needs_faststart = not is_mp4_faststart(video_path)
    if not needs_compress and not needs_faststart:
        return video_path, None

    fd, tmp_path = tempfile.mkstemp(prefix="aegis_meta_upload_", suffix=".mp4")
    os.close(fd)
    if needs_compress:
        # Adaptive video bitrate cap so 60-90s v12 Pure 3D Reels always stay <= 24 MB for reliable IG rupload
        dur_sec = 0.0
        try:
            pr = subprocess.run(
                [
                    FFMPEG_BIN.replace("ffmpeg", "ffprobe"),
                    "-v", "error", "-show_entries", "format=duration",
                    "-of", "default=noprint_wrappers=1:nokey=1", video_path,
                ],
                capture_output=True, text=True, check=False, timeout=15,
            )
            dur_sec = float((pr.stdout or "").strip() or 0.0)
        except Exception:
            dur_sec = 0.0
        target_max_mb = 13.8 if force_ig_norm else 32.0
        a_kbps = 96 if (force_ig_norm and dur_sec > 50.0) else 128
        if dur_sec > 1.0:
            v_kbps = min(3800, max(1150, int((target_max_mb * 8192.0 / dur_sec) - a_kbps - 60)))
        else:
            v_kbps = 3500
        reason = "IG Main@L4.0 <=14MB rupload-safe" if force_ig_norm else f"{fsize / (1024*1024):.1f} MB > {max_bytes / (1024*1024):.0f} MB"
        print(
            f"    [META UPLOAD OPT] Transcoding {os.path.basename(video_path)} ({reason}, dur={dur_sec:.1f}s) "
            f"to crisp IG/FB-safe H.264 Main@L4.0 <={v_kbps} kbps + {a_kbps}k 44.1kHz AAC...",
            flush=True,
        )
        subprocess.run(
            [
                FFMPEG_BIN, "-y", "-v", "error", "-i", video_path,
                "-c:v", "libx264", "-profile:v", "main", "-level:v", "4.0",
                "-preset", "fast", "-crf", "23",
                "-maxrate", f"{v_kbps}k", "-bufsize", f"{v_kbps * 2}k",
                "-g", "60", "-keyint_min", "60", "-sc_threshold", "0",
                "-pix_fmt", "yuv420p", "-r", "30",
                "-c:a", "aac", "-b:a", f"{a_kbps}k", "-ar", "44100", "-ac", "2",
                "-movflags", "+faststart",
                tmp_path,
            ],
            check=True,
            timeout=180,
        )
        print(f"    [META UPLOAD OPT] Ready: {os.path.getsize(tmp_path) / (1024*1024):.1f} MB", flush=True)
    else:
        subprocess.run(
            [FFMPEG_BIN, "-y", "-v", "error", "-i", video_path, "-c", "copy", "-movflags", "+faststart", tmp_path],
            check=True,
            timeout=60,
        )
    return tmp_path, tmp_path


def upload_cover_to_meta_cdn(cover_path: str, page_id: str) -> Tuple[str, str]:
    """
    Uploads a local cover JPG as an UNPUBLISHED temporary Page photo so Meta's own CDN hosts it
    for Instagram Reels `cover_url` — zero external cloud bucket and zero public FB timeline clutter.
    """
    page_token = get_page_access_token(page_id)
    with open(cover_path, "rb") as img_fp:
        resp = requests.post(
            f"{GRAPH_BASE_URL}/{page_id}/photos",
            headers={"Authorization": f"Bearer {page_token}"},
            data={"published": "false", "temporary": "true"},
            files={"source": (os.path.basename(cover_path), img_fp, "image/jpeg")},
            timeout=60,
        )
    up = _check_resp(resp, "Meta unpublished cover upload")
    photo_id = str(up.get("id") or "")
    if not photo_id:
        raise RuntimeError(f"Unpublished cover upload returned no photo id: {up}")

    meta = meta_request(f"{photo_id}", method="GET", data={"fields": "images"}, token_override=page_token)
    images = meta.get("images") or []
    if not images:
        raise RuntimeError(f"Could not retrieve CDN image URL for unpublished photo {photo_id}: {meta}")
    # Pick highest-resolution representation
    best = max(images, key=lambda x: int(x.get("width", 0)) * int(x.get("height", 0)))
    cdn_url = str(best.get("source") or "")
    if not cdn_url.startswith("http"):
        raise RuntimeError(f"Invalid Meta CDN URL for photo {photo_id}: {best}")
    return photo_id, cdn_url


def publish_facebook_reel_local(
    video_path: str,
    description: str,
    cover_path: Optional[str] = None,
    poll_timeout_sec: int = 240,
) -> Dict[str, Any]:
    """
    Publishes a local 9:16 MP4 Reel directly to the Facebook Page via Meta's official
    3-phase `video_reels` resumable binary upload + `/{video_id}/thumbnails` custom cover attachment.
    """
    page_id = get_env_var("META_PAGE_ID", "1434703356392770")
    page_token = get_page_access_token(page_id)
    upload_path, cleanup_path = prepare_faststart_video(video_path, force_ig_norm=True)
    try:
        # Phase 1 + 2: Start video_reels upload session & stream local MP4 with fresh-session retries
        file_size = os.path.getsize(upload_path)
        video_id = ""
        last_fb_err: Optional[Exception] = None
        for attempt in range(1, 4):
            try:
                start_res = meta_request(
                    f"{page_id}/video_reels",
                    method="POST",
                    data={"upload_phase": "start"},
                    token_override=page_token,
                )
                video_id = str(start_res.get("video_id") or "")
                upload_url = str(start_res.get("upload_url") or "")
                if not video_id or not upload_url:
                    raise RuntimeError(f"Facebook video_reels start failed: {start_res}")

                with open(upload_path, "rb") as vfp:
                    up_resp = requests.post(
                        upload_url,
                        headers={
                            "Authorization": f"OAuth {page_token}",
                            "offset": "0",
                            "file_size": str(file_size),
                            "Content-Type": "application/octet-stream",
                        },
                        data=vfp,
                        timeout=420,
                    )
                _check_resp(up_resp, f"Facebook rupload video {video_id}")
                last_fb_err = None
                break
            except Exception as exc:
                last_fb_err = exc
                print(f"    [FB rupload retry {attempt}/3] {exc}", file=sys.stderr, flush=True)
                if attempt < 3:
                    time.sleep(6 * attempt)
        if last_fb_err is not None:
            raise last_fb_err

        # Phase 3: Finish & publish Facebook Reel with caption + hashtags
        finish_res = meta_request(
            f"{page_id}/video_reels",
            method="POST",
            data={
                "upload_phase": "finish",
                "video_id": video_id,
                "video_state": "PUBLISHED",
                "description": description,
            },
            token_override=page_token,
            timeout=90,
        )
        if not finish_res.get("success", True):
            raise RuntimeError(f"Facebook video_reels finish did not succeed: {finish_res}")

        # Phase 4: Wait briefly for video object readiness & attach custom 9:16 thumbnail locally
        thumb_attached = False
        thumb_error: Optional[str] = None
        permalink_url: Optional[str] = None
        deadline = time.time() + poll_timeout_sec
        while time.time() < deadline:
            try:
                st = meta_request(
                    f"{video_id}",
                    method="GET",
                    data={"fields": "status,permalink_url"},
                    token_override=page_token,
                )
                permalink_url = st.get("permalink_url") or permalink_url
                vstat = st.get("status") or {}
                proc_status = (vstat.get("processing_phase") or {}).get("status", "")
                pub_status = (vstat.get("publishing_phase") or {}).get("status", "")
                if proc_status in ("complete", "error") or pub_status == "complete":
                    break
            except Exception:
                pass
            time.sleep(5)

        if cover_path and os.path.isfile(cover_path):
            for attempt in range(3):
                try:
                    with open(cover_path, "rb") as cfp:
                        t_resp = requests.post(
                            f"{GRAPH_BASE_URL}/{video_id}/thumbnails",
                            headers={"Authorization": f"Bearer {page_token}"},
                            data={"is_preferred": "true"},
                            files={"source": (os.path.basename(cover_path), cfp, "image/jpeg")},
                            timeout=60,
                        )
                    _check_resp(t_resp, f"Facebook thumbnail upload {video_id}")
                    thumb_attached = True
                    thumb_error = None
                    break
                except Exception as exc:
                    thumb_error = str(exc)
                    time.sleep(6)

        if not permalink_url:
            try:
                info = meta_request(
                    f"{video_id}", method="GET", data={"fields": "permalink_url"}, token_override=page_token
                )
                permalink_url = info.get("permalink_url")
            except Exception:
                pass

        return {
            "platform": "facebook_reels",
            "video_id": video_id,
            "permalink": (
                f"https://www.facebook.com{permalink_url}"
                if permalink_url and permalink_url.startswith("/")
                else (permalink_url or f"https://www.facebook.com/reel/{video_id}/")
            ),
            "thumbnail_attached": thumb_attached,
            "thumbnail_note": thumb_error,
        }
    finally:
        if cleanup_path and os.path.isfile(cleanup_path):
            os.remove(cleanup_path)


def publish_instagram_reel_local(
    video_path: str,
    caption: str,
    cover_path: Optional[str] = None,
    cover_url: Optional[str] = None,
    share_to_feed: bool = True,
    poll_timeout_sec: int = 360,
) -> Dict[str, Any]:
    """
    Publishes a local 9:16 MP4 Reel directly to Instagram via `upload_type=resumable`
    (`rupload.facebook.com/ig-api-upload`) + custom 9:16 cover via Meta CDN (no external cloud bucket).
    """
    access_token = get_env_var("META_ACCESS_TOKEN")
    page_id = get_env_var("META_PAGE_ID", "1434703356392770")
    ig_id = get_env_var("META_IG_ACCOUNT_ID")
    if not ig_id:
        disc = meta_request(f"{page_id}", method="GET", data={"fields": "instagram_business_account"})
        ig_id = str((disc.get("instagram_business_account") or {}).get("id") or "")
    if not ig_id:
        raise RuntimeError("Could not resolve META_IG_ACCOUNT_ID.")

    resolved_cover_url = cover_url
    cover_photo_id: Optional[str] = None
    if not resolved_cover_url and cover_path and os.path.isfile(cover_path):
        cover_photo_id, resolved_cover_url = upload_cover_to_meta_cdn(cover_path, page_id)

    upload_path, cleanup_path = prepare_faststart_video(video_path, force_ig_norm=True)
    try:
        # Phase 1 + 2: Initialize fresh resumable container & stream local MP4 (fresh container on retry!)
        container_payload: Dict[str, Any] = {
            "media_type": "REELS",
            "upload_type": "resumable",
            "caption": caption,
            "share_to_feed": "true" if share_to_feed else "false",
        }
        if resolved_cover_url:
            container_payload["cover_url"] = resolved_cover_url

        file_size = os.path.getsize(upload_path)
        creation_id = ""
        last_up_err: Optional[Exception] = None
        for attempt in range(1, 5):
            try:
                c_res = meta_request(f"{ig_id}/media", method="POST", data=container_payload)
                creation_id = str(c_res.get("id") or "")
                upload_uri = str(c_res.get("uri") or "")
                if not creation_id or not upload_uri:
                    raise RuntimeError(f"Instagram resumable container init failed: {c_res}")
                time.sleep(2)
                with open(upload_path, "rb") as vfp:
                    up_resp = requests.post(
                        upload_uri,
                        headers={
                            "Authorization": f"OAuth {access_token}",
                            "offset": "0",
                            "file_size": str(file_size),
                            "Content-Type": "application/octet-stream",
                        },
                        data=vfp,
                        timeout=300,
                    )
                _check_resp(up_resp, f"Instagram rupload {creation_id}")
                last_up_err = None
                break
            except Exception as exc:
                last_up_err = exc
                print(f"    [IG fresh-container retry {attempt}/4] {exc}", file=sys.stderr, flush=True)
                if attempt < 4:
                    time.sleep(8 * attempt)
        if last_up_err is not None:
            raise last_up_err

        # Phase 3: Poll container status until FINISHED
        deadline = time.time() + poll_timeout_sec
        status = "IN_PROGRESS"
        last_st: Dict[str, Any] = {}
        while time.time() < deadline:
            st_res = meta_request(f"{creation_id}", method="GET", data={"fields": "status_code,status"})
            last_st = st_res
            status = str(st_res.get("status_code") or "")
            if status == "FINISHED":
                break
            if status in ("ERROR", "EXPIRED"):
                raise RuntimeError(f"Instagram container processing failed ({status}): {st_res}")
            time.sleep(5)
        if status != "FINISHED":
            raise TimeoutError(f"Instagram container {creation_id} timed out in state={status}: {last_st}")

        # Phase 4: Publish container
        pub_res = meta_request(f"{ig_id}/media_publish", method="POST", data={"creation_id": creation_id})
        media_id = str(pub_res.get("id") or "")
        permalink: Optional[str] = None
        if media_id:
            try:
                m_info = meta_request(f"{media_id}", method="GET", data={"fields": "permalink,shortcode"})
                permalink = m_info.get("permalink")
            except Exception:
                pass

        return {
            "platform": "instagram_reels",
            "creation_id": creation_id,
            "media_id": media_id,
            "permalink": permalink,
            "custom_cover_attached": bool(resolved_cover_url),
            "temp_cover_photo_id": cover_photo_id,
        }
    finally:
        if cleanup_path and os.path.isfile(cleanup_path):
            os.remove(cleanup_path)


def publish_instagram_reel(
    video_url: str,
    caption: str,
    cover_url: Optional[str] = None,
    share_to_feed: bool = True,
    poll_timeout_sec: int = 300,
) -> Dict[str, Any]:
    """URL-based Instagram Reels publishing (kept for backward compatibility when video_url is supplied)."""
    ig_id = get_env_var("META_IG_ACCOUNT_ID")
    if not ig_id:
        page_id = get_env_var("META_PAGE_ID", "1434703356392770")
        disc = meta_request(f"{page_id}", method="GET", data={"fields": "instagram_business_account"})
        ig_id = str((disc.get("instagram_business_account") or {}).get("id") or "")
    if not ig_id:
        raise RuntimeError("Could not resolve META_IG_ACCOUNT_ID.")

    container_payload: Dict[str, Any] = {
        "media_type": "REELS",
        "video_url": video_url,
        "caption": caption,
        "share_to_feed": "true" if share_to_feed else "false",
    }
    if cover_url:
        container_payload["cover_url"] = cover_url

    c_res = meta_request(f"{ig_id}/media", method="POST", data=container_payload)
    creation_id = str(c_res.get("id") or "")
    if not creation_id:
        raise RuntimeError(f"Instagram Reels container creation failed: {c_res}")

    deadline = time.time() + poll_timeout_sec
    status = "IN_PROGRESS"
    while time.time() < deadline:
        st_res = meta_request(f"{creation_id}", method="GET", data={"fields": "status_code,status"})
        status = str(st_res.get("status_code") or "")
        if status == "FINISHED":
            break
        if status in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram container processing failed: {st_res}")
        time.sleep(5)
    if status != "FINISHED":
        raise TimeoutError(f"Instagram container {creation_id} timed out in state {status}")

    pub_res = meta_request(f"{ig_id}/media_publish", method="POST", data={"creation_id": creation_id})
    return {"platform": "instagram_reels", "creation_id": creation_id, "media_id": pub_res.get("id")}


def publish_facebook_reel(video_url: str, description: str) -> Dict[str, Any]:
    """URL-based Facebook Reel/Video publishing (backward compatibility)."""
    page_id = get_env_var("META_PAGE_ID", "1434703356392770")
    page_token = get_page_access_token(page_id)
    res = meta_request(
        f"{page_id}/videos",
        method="POST",
        data={
            "file_url": video_url,
            "description": description,
            "published": "true",
        },
        token_override=page_token,
    )
    return {"platform": "facebook_reels", "video_id": res.get("id")}


def publish_youtube_short(
    video_path: str,
    title: str,
    description: str,
    tags: List[str],
    privacy_status: str = "public",
) -> Dict[str, Any]:
    """Uploads a 9:16 <=60s vertical Short to YouTube via Data API v3 OAuth2 refresh token."""
    client_id = get_env_var("YOUTUBE_CLIENT_ID")
    client_secret = get_env_var("YOUTUBE_CLIENT_SECRET")
    refresh_token = get_env_var("YOUTUBE_REFRESH_TOKEN")
    if not (client_id and client_secret and refresh_token):
        raise ValueError("Missing YOUTUBE_CLIENT_ID / YOUTUBE_CLIENT_SECRET / YOUTUBE_REFRESH_TOKEN.")

    token_data = urllib.parse.urlencode(
        {
            "client_id": client_id,
            "client_secret": client_secret,
            "refresh_token": refresh_token,
            "grant_type": "refresh_token",
        }
    ).encode("utf-8")
    tok_req = urllib.request.Request("https://oauth2.googleapis.com/token", data=token_data, method="POST")
    with urllib.request.urlopen(tok_req, timeout=20) as resp:
        access_token = json.loads(resp.read().decode("utf-8"))["access_token"]

    metadata = {
        "snippet": {
            "title": title[:100],
            "description": description[:4900],
            "tags": tags[:15],
            "categoryId": "28",
            "defaultLanguage": "hi",
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": False,
        },
    }
    meta_bytes = json.dumps(metadata).encode("utf-8")
    file_size = os.path.getsize(video_path)
    init_req = urllib.request.Request(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        data=meta_bytes,
        method="POST",
    )
    init_req.add_header("Authorization", f"Bearer {access_token}")
    init_req.add_header("Content-Type", "application/json; charset=UTF-8")
    init_req.add_header("X-Upload-Content-Length", str(file_size))
    init_req.add_header("X-Upload-Content-Type", "video/mp4")

    with urllib.request.urlopen(init_req, timeout=30) as init_resp:
        upload_url = init_resp.headers.get("Location")
    if not upload_url:
        raise RuntimeError("YouTube Data API did not return resumable upload Location header.")

    with open(video_path, "rb") as fp:
        video_bytes = fp.read()
    up_req = urllib.request.Request(upload_url, data=video_bytes, method="PUT")
    up_req.add_header("Authorization", f"Bearer {access_token}")
    up_req.add_header("Content-Type", "video/mp4")
    up_req.add_header("Content-Length", str(file_size))
    with urllib.request.urlopen(up_req, timeout=180) as up_resp:
        yt_res = json.loads(up_resp.read().decode("utf-8"))

    vid = yt_res.get("id")
    return {"platform": "youtube_shorts", "video_id": vid, "url": f"https://youtube.com/shorts/{vid}"}


def write_approval_bundle(
    manifest: Dict[str, Any],
    video_path: str,
    cover_path: Optional[str],
    run_folder_name: Optional[str] = None,
) -> str:
    date_str = manifest["date"]
    folder_id = run_folder_name or date_str
    bundle_dir = os.path.join(READY_DIR, folder_id)
    os.makedirs(bundle_dir, exist_ok=True)
    dst_video = os.path.join(bundle_dir, f"{manifest['slug']}_1080x1920.mp4")
    shutil.copy2(video_path, dst_video)
    dst_cover = None
    if cover_path and os.path.isfile(cover_path):
        dst_cover = os.path.join(bundle_dir, f"{manifest['slug']}_cover.jpg")
        shutil.copy2(cover_path, dst_cover)
    grid_src = os.path.join(os.path.dirname(video_path), "cover_grid_1080x1080.jpg")
    dst_grid = None
    if os.path.isfile(grid_src):
        dst_grid = os.path.join(bundle_dir, f"{manifest['slug']}_ig_grid_1080x1080.jpg")
        shutil.copy2(grid_src, dst_grid)

    bundle = {
        "status": "AWAITING_APPROVAL",
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "run_id": folder_id,
        "date": date_str,
        "scheduled_publish_ist": manifest.get("scheduled_publish_ist"),
        "pillar": manifest["pillar"],
        "slug": manifest["slug"],
        "title": manifest["title"],
        "video_path": dst_video,
        "cover_path": dst_cover,
        "ig_grid_cover_path": dst_grid,
        "sources": manifest.get("sources", []),
        "disclaimer": manifest.get("disclaimer", ""),
        "social_metadata": manifest.get("social_metadata", {}),
        "approve_command": (
            f'{sys.executable} "{os.path.abspath(__file__)}" '
            f'--bundle "{os.path.join(bundle_dir, "publish_bundle.json")}" '
            f'--mode autopublish --platforms instagram,facebook'
        ),
    }
    bundle_json = os.path.join(bundle_dir, "publish_bundle.json")
    with open(bundle_json, "w", encoding="utf-8") as f:
        json.dump(bundle, f, indent=2, ensure_ascii=False)
    return bundle_json


def record_in_ledger(
    slug: str,
    date_str: str,
    title: str,
    results: List[Dict[str, Any]],
    errors: List[str],
) -> None:
    if not os.path.isfile(LEDGER_PATH):
        return
    with open(LEDGER_PATH, "r", encoding="utf-8") as f:
        ledger = json.load(f)
    covered = ledger.setdefault("covered_slugs", [])
    if slug and slug.lower() not in [str(s).lower() for s in covered]:
        covered.append(slug.lower())
    published = ledger.setdefault("published_reels", [])
    existing = next((r for r in published if r.get("slug") == slug), None)
    if existing is None:
        existing = {"date": date_str, "slug": slug, "title": title, "platforms": {}}
        published.append(existing)
    existing["last_updated_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
    existing.setdefault("platforms", {})
    for res in results:
        existing["platforms"][res["platform"]] = res
    if errors:
        existing["last_errors"] = errors
    else:
        existing.pop("last_errors", None)
    with open(LEDGER_PATH, "w", encoding="utf-8") as f:
        json.dump(ledger, f, indent=2, ensure_ascii=False)


def _enforce_gate5_qa(run_dir: Optional[str], skip_qa: bool = False) -> None:
    if skip_qa:
        return
    if not run_dir or not os.path.isdir(run_dir):
        raise RuntimeError(f"GATE5_QA_MISSING_RUN_DIR: Cannot locate source run directory ({run_dir}) for Gate 5 QA.")
    script_dir = os.path.dirname(os.path.abspath(__file__))
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
    import verify_reel_edit_qa  # noqa: E402

    qa = verify_reel_edit_qa.verify_reel(run_dir, write_grid=True)
    if not qa.get("passed"):
        raise RuntimeError(f"GATE5_QA_FAILED ({os.path.basename(run_dir)}): {qa.get('errors')}")
    print(f"  [GATE 5 PASS] {os.path.basename(run_dir)} verified clean before publishing.", flush=True)


def publish_single_bundle(
    bundle_path: str,
    platforms: List[str],
    force: bool = False,
    skip_qa: bool = False,
) -> Dict[str, Any]:
    with open(bundle_path, "r", encoding="utf-8") as f:
        bundle = json.load(f)

    slug = bundle["slug"]
    title = bundle["title"]
    video_path = bundle["video_path"]
    cover_path = bundle.get("cover_path")
    social = bundle.get("social_metadata") or {}
    ig_caption = enrich_caption(social.get("instagram_caption") or title, slug)
    fb_raw = (social.get("facebook_caption") or "").strip()
    fb_caption = fb_raw[:2190] if fb_raw else ig_caption

    if not os.path.isfile(video_path):
        raise FileNotFoundError(f"Video file not found: {video_path}")

    run_id = bundle.get("run_id") or os.path.basename(os.path.dirname(bundle_path))
    candidate_run_dir = os.path.join(STUDIO_ROOT, "daily_runs", run_id)
    if os.path.isdir(candidate_run_dir):
        _enforce_gate5_qa(candidate_run_dir, skip_qa=skip_qa)
    elif not skip_qa:
        raise RuntimeError(f"GATE5_QA_MISSING_RUN_DIR: {candidate_run_dir} not found (pass --skip-qa only for manual override).")

    # Hard Anti-Duplicate Topic Guard against live IG/FB posts and published ledger (unless --force)
    if not force:
        script_dir = os.path.dirname(os.path.abspath(__file__))
        if script_dir not in sys.path:
            sys.path.insert(0, script_dir)
        import topic_dedup_guard as dedup  # noqa: E402

        src_urls = [str(s.get("url") or "") for s in (bundle.get("sources") or []) if isinstance(s, dict) and s.get("url")]
        dup = dedup.check_topic_duplicate(
            slug=slug,
            title=title,
            topic_term=str(bundle.get("topic_term") or ""),
            urls=src_urls,
            exclude_run_id=run_id,
            exclude_self_slug_in_ledger=True,
            refresh_live=True,
        )
        if dup.get("is_duplicate"):
            raise RuntimeError(
                f"DUPLICATE_TOPIC_BLOCKED ({run_id}): {dup['reason']} matched {dup['matched_source']} "
                f"(pass --force only for intentional re-post)."
            )

    pub_map: Dict[str, Any] = bundle.setdefault("published_platforms", {})
    results: List[Dict[str, Any]] = []
    errors: List[str] = []

    # 1. Facebook Page Reels (100% local binary + native thumbnail upload)
    if "facebook" in platforms:
        if pub_map.get("facebook_reels") and not force:
            print(f"  [SKIP] facebook_reels already published for {slug} ({pub_map['facebook_reels'].get('video_id')})", flush=True)
        else:
            print(f"  [FB] Uploading local MP4 + thumbnail for {slug}...", flush=True)
            try:
                fb_res = publish_facebook_reel_local(video_path, fb_caption, cover_path=cover_path)
                pub_map["facebook_reels"] = fb_res
                results.append(fb_res)
                print(
                    f"  [FB OK] video_id={fb_res['video_id']} | thumb={fb_res['thumbnail_attached']} | {fb_res['permalink']}",
                    flush=True,
                )
            except Exception as exc:
                errors.append(f"facebook: {exc}")
                print(f"  [FB ERR] {slug}: {exc}", file=sys.stderr, flush=True)

    # 2. Instagram Reels (100% local binary rupload + custom 9:16 cover via Meta unpublished CDN,
    #    with automatic fallback to Meta's own hosted FB Reel CDN source URL if IG rupload returns HTTP 400)
    if "instagram" in platforms:
        if pub_map.get("instagram_reels") and not force:
            print(f"  [SKIP] instagram_reels already published for {slug} ({pub_map['instagram_reels'].get('media_id')})", flush=True)
        else:
            print(f"  [IG] Uploading local MP4 + custom 9:16 cover for {slug}...", flush=True)
            try:
                ig_res = publish_instagram_reel_local(video_path, ig_caption, cover_path=cover_path)
                pub_map["instagram_reels"] = ig_res
                results.append(ig_res)
                print(
                    f"  [IG OK] media_id={ig_res['media_id']} | cover={ig_res['custom_cover_attached']} | {ig_res.get('permalink')}",
                    flush=True,
                )
            except Exception as exc:
                fb_vid = str((pub_map.get("facebook_reels") or {}).get("video_id") or "")
                fallback_ok = False
                if fb_vid:
                    print(
                        f"  [IG FALLBACK] Local rupload failed ({exc}); pulling hosted Meta CDN source from FB video {fb_vid}...",
                        file=sys.stderr,
                        flush=True,
                    )
                    try:
                        page_id = get_env_var("META_PAGE_ID", "1434703356392770")
                        ptok = get_page_access_token(page_id)
                        fb_info = meta_request(f"{fb_vid}", method="GET", data={"fields": "source"}, token_override=ptok)
                        fb_src = str(fb_info.get("source") or "")
                        if fb_src.startswith("http"):
                            cov_url: Optional[str] = None
                            if cover_path and os.path.isfile(cover_path):
                                _, cov_url = upload_cover_to_meta_cdn(cover_path, page_id)
                            ig_res = publish_instagram_reel(
                                video_url=fb_src,
                                caption=ig_caption,
                                cover_url=cov_url,
                                share_to_feed=True,
                            )
                            ig_res["upload_fallback"] = f"fb_cdn_source:{fb_vid}"
                            pub_map["instagram_reels"] = ig_res
                            results.append(ig_res)
                            fallback_ok = True
                            print(
                                f"  [IG OK via FB CDN] media_id={ig_res['media_id']} | cover={bool(cov_url)} | {ig_res.get('permalink')}",
                                flush=True,
                            )
                    except Exception as fb_exc:
                        exc = RuntimeError(f"{exc} | fb_cdn_fallback: {fb_exc}")
                if not fallback_ok:
                    # Fallback 2: First-party GCS temporary staging (20+ MiB/s upload -> instant Meta pull -> auto-delete)
                    gcloud_bin = (shutil.which("gcloud") or os.path.expanduser("~/google-cloud-sdk/bin/gcloud"))
                    gcs_bucket = os.environ.get("AEGIS_IG_TEMP_GCS_BUCKET", "deoyani-ott.appspot.com")
                    if os.path.isfile(gcloud_bin) and gcs_bucket:
                        gcs_obj = f"_tmp_ig_upload/{slug}_{int(time.time())}.mp4"
                        gcs_uri = f"gs://{gcs_bucket}/{gcs_obj}"
                        gcs_url = f"https://storage.googleapis.com/{gcs_bucket}/{gcs_obj}"
                        tmp_up, tmp_clean = prepare_faststart_video(video_path, max_bytes=26 * 1024 * 1024, force_ig_norm=False)
                        uploaded_gcs = False
                        try:
                            print(f"  [IG FALLBACK 2] Staging crisp MP4 via first-party GCS ({gcs_uri})...", flush=True)
                            subprocess.run([gcloud_bin, "storage", "cp", "--content-type=video/mp4", tmp_up, gcs_uri], check=True, timeout=300)
                            uploaded_gcs = True
                            subprocess.run([gcloud_bin, "storage", "objects", "update", gcs_uri, "--add-acl-grant=entity=allUsers,role=READER"], check=True, timeout=30)
                            page_id = get_env_var("META_PAGE_ID", "1434703356392770")
                            cov_url2: Optional[str] = None
                            if cover_path and os.path.isfile(cover_path):
                                _, cov_url2 = upload_cover_to_meta_cdn(cover_path, page_id)
                            ig_res = publish_instagram_reel(video_url=gcs_url, caption=ig_caption, cover_url=cov_url2, share_to_feed=True)
                            ig_res["upload_fallback"] = f"gcs_temp:{gcs_bucket}"
                            pub_map["instagram_reels"] = ig_res
                            results.append(ig_res)
                            fallback_ok = True
                            print(f"  [IG OK via GCS CDN] media_id={ig_res['media_id']} | cover={bool(cov_url2)} | {ig_res.get('permalink')}", flush=True)
                        except Exception as gcs_exc:
                            exc = RuntimeError(f"{exc} | gcs_fallback: {gcs_exc}")
                        finally:
                            if tmp_clean and os.path.isfile(tmp_clean):
                                os.remove(tmp_clean)
                            if uploaded_gcs:
                                subprocess.run([gcloud_bin, "storage", "rm", "-q", gcs_uri], check=False, timeout=30)
                if not fallback_ok:
                    errors.append(f"instagram: {exc}")
                    print(f"  [IG ERR] {slug}: {exc}", file=sys.stderr, flush=True)

    # 3. Optional YouTube Shorts
    if "youtube" in platforms:
        if pub_map.get("youtube_shorts") and not force:
            print(f"  [SKIP] youtube_shorts already published for {slug}", flush=True)
        else:
            try:
                yt_res = publish_youtube_short(
                    video_path,
                    social.get("youtube_title") or title,
                    social.get("youtube_description") or ig_caption,
                    social.get("hashtags", ["AegisHealthAI", "Shorts"]),
                )
                pub_map["youtube_shorts"] = yt_res
                results.append(yt_res)
            except Exception as exc:
                errors.append(f"youtube: {exc}")
                print(f"  [YT ERR] {slug}: {exc}", file=sys.stderr, flush=True)

    all_requested_done = all(
        (
            ("facebook_reels" in pub_map if p == "facebook" else True)
            and ("instagram_reels" in pub_map if p == "instagram" else True)
            and ("youtube_shorts" in pub_map if p == "youtube" else True)
        )
        for p in platforms
    )
    bundle["status"] = "PUBLISHED" if all_requested_done and not errors else ("PARTIAL" if pub_map else bundle.get("status", "AWAITING_APPROVAL"))
    bundle["last_publish_attempt_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
    with open(bundle_path, "w", encoding="utf-8") as f:
        json.dump(bundle, f, indent=2, ensure_ascii=False)

    if results or errors:
        record_in_ledger(slug, bundle.get("date", ""), title, results, errors)

    if results:
        try:
            script_dir = os.path.dirname(os.path.abspath(__file__))
            if script_dir not in sys.path:
                sys.path.insert(0, script_dir)
            import sync_meta_reel_rules  # noqa: E402

            sync_res = sync_meta_reel_rules.sync_bundle_to_edge(bundle_path)
            print(
                f"  [EDGE RULE SYNC OK] {slug}: synced={sync_res.get('syncedCount')} keys={sync_res.get('keysWritten')}",
                flush=True,
            )
        except Exception as sync_exc:
            print(f"  [EDGE RULE SYNC WARN] {slug}: {sync_exc}", file=sys.stderr, flush=True)

    return {"slug": slug, "run_id": bundle.get("run_id"), "status": bundle["status"], "published": pub_map, "errors": errors}


def main() -> int:
    parser = argparse.ArgumentParser(description="Aegis Health AI Multi-Platform Local-First Reels Publisher (v2.0)")
    parser.add_argument("--manifest", help="Path to reel_manifest.json")
    parser.add_argument("--bundle", help="Path to ready_to_publish/<run_id>/publish_bundle.json")
    parser.add_argument("--publish-all-staged", action="store_true", help="Publish all staged bundles inside ready_to_publish/")
    parser.add_argument("--only", nargs="*", default=[], help="Optional folder names inside ready_to_publish/ to publish")
    parser.add_argument(
        "--mode",
        default="approval_queue",
        choices=["approval_queue", "autopublish", "dry_run"],
        help="Staging approval_queue (safe default), live autopublish, or dry_run",
    )
    parser.add_argument("--video-url", help="Optional public HTTPS URL override (if omitted, uploads local MP4 directly!)")
    parser.add_argument("--cover-url", help="Optional public HTTPS cover URL override")
    parser.add_argument("--platforms", default="instagram,facebook", help="Comma-separated platforms: instagram,facebook,youtube")
    parser.add_argument("--delay-sec", type=int, default=12, help="Pause between consecutive Reels in batch mode")
    parser.add_argument("--force", action="store_true", help="Re-publish even if already recorded in publish_bundle.json")
    parser.add_argument("--skip-qa", action="store_true", help="Manual override to bypass Gate 5 pre-publish Edit & Fact QA")
    args = parser.parse_args()

    platforms = [p.strip().lower() for p in args.platforms.split(",") if p.strip()]

    # Mode A: Publish a single staged bundle or all staged bundles in ready_to_publish/
    if args.bundle or args.publish_all_staged:
        if args.bundle:
            bundle_paths = [args.bundle]
        else:
            bundle_paths = []
            for name in sorted(os.listdir(READY_DIR)):
                if name.startswith((".", "_")):
                    continue
                if args.only and name not in args.only:
                    continue
                bj = os.path.join(READY_DIR, name, "publish_bundle.json")
                if os.path.isfile(bj):
                    bundle_paths.append(bj)
        if not bundle_paths:
            print("No matching publish_bundle.json files found.", file=sys.stderr)
            return 1

        summary: List[Dict[str, Any]] = []
        any_errors = False
        for idx, bp in enumerate(bundle_paths, 1):
            print(f"\n=== [{idx}/{len(bundle_paths)}] Publishing {os.path.basename(os.path.dirname(bp))} ===", flush=True)
            res = publish_single_bundle(bp, platforms=platforms, force=args.force, skip_qa=args.skip_qa)
            summary.append(res)
            if res["errors"]:
                any_errors = True
            if idx < len(bundle_paths) and args.delay_sec > 0:
                time.sleep(args.delay_sec)

        print("\n=== BATCH PUBLISH SUMMARY ===", flush=True)
        print(json.dumps(summary, indent=2, ensure_ascii=False))
        return 1 if any_errors else 0

    # Mode B: Manifest flow (used by daily pipeline / run_batch_reels.py)
    if not args.manifest:
        parser.error("Provide --manifest, --bundle, or --publish-all-staged")

    with open(args.manifest, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    run_dir = os.path.dirname(os.path.abspath(args.manifest))
    video_path = os.path.join(run_dir, "final_reel_1080x1920.mp4")
    cover_path = os.path.join(run_dir, "cover_thumbnail_1080x1920.jpg")

    if not os.path.isfile(video_path):
        print(f"Error: Final rendered video not found at {video_path}", file=sys.stderr)
        return 2

    if args.mode == "autopublish":
        _enforce_gate5_qa(run_dir, skip_qa=args.skip_qa)

    run_folder_name = os.path.basename(run_dir)
    bundle_json = write_approval_bundle(
        manifest,
        video_path,
        cover_path if os.path.isfile(cover_path) else None,
        run_folder_name=run_folder_name,
    )
    if args.mode in ("approval_queue", "dry_run"):
        print(f"[{args.mode.upper()}] Staged ready-to-publish bundle -> {bundle_json}", flush=True)
        return 0

    if args.video_url:
        social = manifest["social_metadata"]
        caption = enrich_caption(social["instagram_caption"], manifest["slug"])
        results: List[Dict[str, Any]] = []
        errors: List[str] = []
        if "instagram" in platforms:
            try:
                results.append(publish_instagram_reel(args.video_url, caption, args.cover_url))
            except Exception as exc:
                errors.append(f"instagram: {exc}")
        if "facebook" in platforms:
            try:
                results.append(publish_facebook_reel(args.video_url, caption))
            except Exception as exc:
                errors.append(f"facebook: {exc}")
        record_in_ledger(manifest["slug"], manifest["date"], manifest["title"], results, errors)
        print(json.dumps({"published": results, "errors": errors}, indent=2))
        return 1 if errors else 0

    # Default autopublish uses 100% local binary upload!
    res = publish_single_bundle(bundle_json, platforms=platforms, force=args.force, skip_qa=args.skip_qa)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 1 if res["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
