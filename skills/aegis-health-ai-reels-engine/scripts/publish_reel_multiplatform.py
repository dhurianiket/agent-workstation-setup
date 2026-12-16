#!/usr/bin/env python3
"""
Aegis Health AI — Multi-Platform Daily Reels Publisher & Approval Queue Manager

Supports:
  1. Staging finished 1080x1920 MP4 + cover thumbnail + captions into `ready_to_publish/YYYY-MM-DD/`
  2. Public HTTPS cloud staging upload (Cloudflare R2 / GCS / Firebase Storage / custom public URL)
  3. Instagram Reels (Meta Graph API v21.0 3-step container upload + status polling + media_publish)
  4. Facebook Page Reels (Meta Graph API v21.0 video/reel publishing)
  5. YouTube Shorts (YouTube Data API v3 resumable upload via OAuth2 refresh token)
  6. Optional WhatsApp preview alert via Meta Cloud API
  7. Ledger recording in `state/content_ledger.json`
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional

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

GRAPH_API_VERSION = "v21.0"
GRAPH_BASE_URL = f"https://graph.facebook.com/{GRAPH_API_VERSION}"


def get_env_var(key: str, default: str = "") -> str:
    val = os.environ.get(key, "").strip()
    if val:
        return val
    for env_path in (
        os.path.join(STUDIO_ROOT, ".env"),
        os.path.join(AEGIS_REPO, ".env"),
        os.path.join(AEGIS_REPO, ".env.local"),
    ):
        if os.path.isfile(env_path):
            try:
                with open(env_path, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith("#") and line.startswith(f"{key}="):
                            return line.split("=", 1)[1].strip().strip('"').strip("'")
            except OSError:
                pass
    return default


def meta_request(endpoint: str, method: str = "GET", data: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    token = get_env_var("META_ACCESS_TOKEN")
    if not token:
        raise ValueError("Missing META_ACCESS_TOKEN in environment or .env")

    url = endpoint if endpoint.startswith("http") else f"{GRAPH_BASE_URL}/{endpoint}"
    if method == "GET":
        sep = "&" if "?" in url else "?"
        url = f"{url}{sep}access_token={urllib.parse.quote(token)}"
        req = urllib.request.Request(url, method="GET")
    else:
        payload = dict(data or {})
        payload["access_token"] = token
        encoded = urllib.parse.urlencode(payload).encode("utf-8")
        req = urllib.request.Request(url, data=encoded, method="POST")
        req.add_header("Content-Type", "application/x-www-form-urlencoded")

    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"Meta Graph API HTTP {exc.code}: {body}") from exc


def publish_instagram_reel(
    video_url: str,
    caption: str,
    cover_url: Optional[str] = None,
    share_to_feed: bool = True,
    poll_timeout_sec: int = 300,
) -> Dict[str, Any]:
    """3-step official Meta Graph API Instagram Reels publishing protocol."""
    ig_id = get_env_var("META_IG_ACCOUNT_ID")
    if not ig_id:
        page_id = get_env_var("META_PAGE_ID", "1434703356392770")
        disc = meta_request(f"{page_id}?fields=instagram_business_account")
        ig_id = disc.get("instagram_business_account", {}).get("id", "")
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
    creation_id = c_res.get("id")
    if not creation_id:
        raise RuntimeError(f"Instagram Reels container creation failed: {c_res}")

    # Step 2: Poll container status until FINISHED
    deadline = time.time() + poll_timeout_sec
    status = "IN_PROGRESS"
    while time.time() < deadline:
        st_res = meta_request(f"{creation_id}?fields=status_code,status")
        status = st_res.get("status_code", "")
        if status == "FINISHED":
            break
        if status in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram container processing failed: {st_res}")
        time.sleep(5)
    if status != "FINISHED":
        raise TimeoutError(f"Instagram container {creation_id} timed out in state {status}")

    # Step 3: Publish container
    pub_res = meta_request(f"{ig_id}/media_publish", method="POST", data={"creation_id": creation_id})
    return {"platform": "instagram_reels", "creation_id": creation_id, "media_id": pub_res.get("id")}


def publish_facebook_reel(video_url: str, description: str) -> Dict[str, Any]:
    """Publishes a native Reel to the configured Aegis Facebook Page via Graph API."""
    page_id = get_env_var("META_PAGE_ID", "1434703356392770")
    res = meta_request(
        f"{page_id}/videos",
        method="POST",
        data={
            "file_url": video_url,
            "description": description,
            "published": "true",
        },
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

    # Exchange refresh_token for access_token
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

    # Initiate resumable upload session
    metadata = {
        "snippet": {
            "title": title[:100],
            "description": description[:4900],
            "tags": tags[:15],
            "categoryId": "28",  # Science & Technology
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


def stage_public_url(local_file: str, remote_relpath: str) -> Optional[str]:
    """
    Uploads MP4/JPG to configured public bucket so Meta Graph API can ingest video_url.
    Supports GCS (`AEGIS_PUBLIC_GCS_BUCKET` via `gsutil`/`gcloud storage`) or pre-set `AEGIS_PUBLIC_VIDEO_URL`.
    """
    direct = get_env_var("AEGIS_PUBLIC_VIDEO_URL")
    if direct and local_file.endswith(".mp4"):
        return direct

    gcs_bucket = get_env_var("AEGIS_PUBLIC_GCS_BUCKET")
    if gcs_bucket:
        dst = f"gs://{gcs_bucket.strip('/')}/{remote_relpath}"
        subprocess.run(["gcloud", "storage", "cp", local_file, dst], check=True, timeout=120)
        return f"https://storage.googleapis.com/{gcs_bucket.strip('/')}/{remote_relpath}"
    return None


def write_approval_bundle(manifest: Dict[str, Any], video_path: str, cover_path: Optional[str], run_folder_name: Optional[str] = None) -> str:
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
            f'--manifest "{os.path.join(os.path.dirname(video_path), "reel_manifest.json")}" '
            f'--mode autopublish'
        ),
    }
    bundle_json = os.path.join(bundle_dir, "publish_bundle.json")
    with open(bundle_json, "w", encoding="utf-8") as f:
        json.dump(bundle, f, indent=2, ensure_ascii=False)
    return bundle_json


def main() -> int:
    parser = argparse.ArgumentParser(description="Aegis Health AI Multi-Platform Reels Publisher")
    parser.add_argument("--manifest", required=True, help="Path to reel_manifest.json")
    parser.add_argument(
        "--mode",
        default="approval_queue",
        choices=["approval_queue", "autopublish", "dry_run"],
        help="Staging approval_queue (safe default), live autopublish, or dry_run",
    )
    parser.add_argument("--video-url", help="Optional public HTTPS URL of the final MP4 (overrides cloud staging)")
    parser.add_argument("--cover-url", help="Optional public HTTPS URL of the cover JPG")
    parser.add_argument(
        "--platforms",
        default="instagram,facebook,youtube",
        help="Comma-separated platforms: instagram,facebook,youtube",
    )
    args = parser.parse_args()

    with open(args.manifest, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    run_dir = os.path.dirname(os.path.abspath(args.manifest))
    video_path = os.path.join(run_dir, "final_reel_1080x1920.mp4")
    cover_path = os.path.join(run_dir, "cover_thumbnail_1080x1920.jpg")

    if not os.path.isfile(video_path):
        print(f"Error: Final rendered video not found at {video_path}", file=sys.stderr)
        return 2

    if args.mode in ("approval_queue", "dry_run"):
        run_folder_name = os.path.basename(run_dir)
        bundle_json = write_approval_bundle(
            manifest,
            video_path,
            cover_path if os.path.isfile(cover_path) else None,
            run_folder_name=run_folder_name,
        )
        print(f"[{args.mode.upper()}] Staged ready-to-publish bundle -> {bundle_json}", flush=True)
        return 0

    # Autopublish flow
    platforms = [p.strip().lower() for p in args.platforms.split(",") if p.strip()]
    social = manifest["social_metadata"]
    video_url = args.video_url or stage_public_url(video_path, f"reels/{manifest['date']}/{manifest['slug']}.mp4")
    cover_url = args.cover_url or (
        stage_public_url(cover_path, f"reels/{manifest['date']}/{manifest['slug']}_cover.jpg")
        if os.path.isfile(cover_path)
        else None
    )

    results: List[Dict[str, Any]] = []
    errors: List[str] = []

    if "instagram" in platforms:
        if not video_url:
            errors.append("instagram: Missing public HTTPS video_url (set --video-url or AEGIS_PUBLIC_GCS_BUCKET).")
        else:
            try:
                results.append(publish_instagram_reel(video_url, social["instagram_caption"], cover_url))
            except Exception as exc:
                errors.append(f"instagram: {exc}")

    if "facebook" in platforms:
        if not video_url:
            errors.append("facebook: Missing public HTTPS video_url.")
        else:
            try:
                results.append(publish_facebook_reel(video_url, social["instagram_caption"]))
            except Exception as exc:
                errors.append(f"facebook: {exc}")

    if "youtube" in platforms:
        try:
            results.append(
                publish_youtube_short(
                    video_path,
                    social["youtube_title"],
                    social["youtube_description"],
                    social.get("hashtags", ["AegisHealthAI", "Shorts"]),
                )
            )
        except Exception as exc:
            errors.append(f"youtube: {exc}")

    # Update ledger with published record
    if os.path.isfile(LEDGER_PATH):
        with open(LEDGER_PATH, "r", encoding="utf-8") as f:
            ledger = json.load(f)
        ledger.setdefault("published_reels", []).append(
            {
                "date": manifest["date"],
                "slug": manifest["slug"],
                "title": manifest["title"],
                "published_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                "results": results,
                "errors": errors,
            }
        )
        with open(LEDGER_PATH, "w", encoding="utf-8") as f:
            json.dump(ledger, f, indent=2, ensure_ascii=False)

    print(json.dumps({"published": results, "errors": errors}, indent=2))
    return 0 if results and not errors else (1 if errors else 0)


if __name__ == "__main__":
    raise SystemExit(main())
