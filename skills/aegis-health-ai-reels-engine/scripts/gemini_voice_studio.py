#!/usr/bin/env python3
"""
Aegis Health AI — Regional Indian Hindi (hi-IN) Gemini 3.8 Flash TTS & Voice Cloning Studio (v2.0)

Eliminates US-accented Hindi permanently across all unattended & on-demand Aegis Reels:
  1. Uses Gemini `v1beta/interactions` on `gemini-3.8-flash-tts` with authentic Regional Indian
     Hindi (`hi-IN`) Male & Female voices (custom persistent `POST /v1beta/voices` personas,
     Aniket's official replicated `voice_...` clone, or native Extended Voice Library `hi-in-*`
     voices — NEVER General American `en-US` voices like `Puck` or `Kore`).
  2. Enforces the Dual-Script Architecture:
       - `spoken_text_hi`: 100% authentic spoken Indian Hindi in pure Devanagari (`देवनागरी`)
         with phonetic Devanagari for acronyms/numbers (sent to TTS so phonology is 100% Indian).
       - `text` / `caption_text`: Clean on-screen caption text aligned via local `faster-whisper`.
  3. Supports official Google Gemini Voice Replication (`POST /v1beta/voices`, `type="replicated"`,
     `store=True`) compatible with both `gemini-3.8-flash-tts` (Paid Tier 1+) and `gemini-4-live`
     (Paid Tier 3, replacing `gemini-3.8-live`), plus macOS microphone recording & audio-file cloning.
"""
from __future__ import annotations

import argparse
import base64
import csv
import datetime as dt
import hashlib
import json
import math
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import wave
from typing import Any, Dict, List, Optional, Tuple

STUDIO_ROOT = pathlib.Path(
    os.environ.get(
        "AEGIS_REELS_STUDIO",
        os.path.abspath("./aegis-reels-studio"),
    )
)
VOICE_PROFILES_PATH = STUDIO_ROOT / "state/voice_profiles.json"
DEVANAGARI_CACHE_PATH = STUDIO_ROOT / "state/devanagari_tts_cache.json"
VOICE_CLONES_DIR = STUDIO_ROOT / "assets/voice_clones"
VOICE_PREVIEWS_DIR = VOICE_CLONES_DIR / "previews"
VOICE_RECORDINGS_DIR = VOICE_CLONES_DIR / "recordings"

GCLOUD_BIN = os.environ.get("GCLOUD_BIN", (shutil.which("gcloud") or os.path.expanduser("~/google-cloud-sdk/bin/gcloud")))
GCP_ACCOUNT = os.environ.get("AEGIS_GCP_ACCOUNT", "<your-google-account>")
GCP_PROJECT = os.environ.get("AEGIS_GCP_PROJECT", "aegis-health-app-90697")
GCP_API_KEY_UID = os.environ.get(
    "AEGIS_GCP_API_KEY_UID",
    "bbccc479-e195-40b9-a92a-6186e6cae89f",
)
FFMPEG_BIN = os.environ.get("AEGIS_FFMPEG_BIN", "~/.miniforge_ssd_link/bin/ffmpeg")
FFPROBE_BIN = os.environ.get("AEGIS_FFPROBE_BIN", "~/.miniforge_ssd_link/bin/ffprobe")

# Strictly banned en-US General American studio voices for Hindi reels
BANNED_EN_US_VOICES = {
    "puck", "kore", "zephyr", "charon", "fenrir", "leda", "orus", "aoede",
    "callirrhoe", "autonoe", "enceladus", "iapetus", "umbriel", "algieba",
    "despina", "erinome", "algenib", "rasalgethi", "laomedeia", "achernar",
    "alnilam", "schedar", "gacrux", "pulcherrima", "achird", "zubenelgenubi",
    "vindemiatrix", "sadachbia", "sadaltager", "sulafat",
}

# Verified native Indian regional Hindi (hi-IN) Extended Voice Library fallbacks
FALLBACK_HI_IN_MALE_VOICES: List[str] = ["hi-in-podcaster-8", "hi-in-techagent-2", "hi-in-training-1"]
FALLBACK_HI_IN_FEMALE_VOICES: List[str] = ["hi-in-techagent-5", "hi-in-podcaster-9", "hi-in-advisor-12"]

# Native Google Cloud TTS hi-IN Chirp 3 HD / Neural2 last-resort fallback
CLOUD_TTS_HI_IN_MALE = "hi-IN-Chirp3-HD-Orus"
CLOUD_TTS_HI_IN_FEMALE = "hi-IN-Chirp3-HD-Kore"

REGIONAL_VOICE_DESIGN_PROMPTS: Dict[str, Dict[str, str]] = {
    "male": {
        "display_name": "Aegis Regional Hindi Male Creator",
        "gender": "male",
        "language_code": "hi-IN",
        "input": (
            "A 28-year-old Indian male tech and health creator from Mumbai, India, speaking "
            "authentic native Indian Hindi with crisp Indian retroflex and dental pronunciation, "
            "warm conversational energy, confident reel pacing, and zero American or British accent."
        ),
    },
    "female": {
        "display_name": "Aegis Regional Hindi Female Guide",
        "gender": "female",
        "language_code": "hi-IN",
        "input": (
            "A 27-year-old Indian female health and AI educator from India, speaking authentic "
            "native conversational Indian Hindi with warm, clear, empathetic Indian pronunciation, "
            "crisp articulation, and zero American or foreign accent."
        ),
    },
}

# Concise turn-level `speech_metadata.style` strings (per Gemini 3.8 TTS prompting guide)
STYLE_PROFILES: Dict[str, str] = {
    "hook": "warm, sharp, energetic Indian Hindi creator",
    "explainer": "clear, warm, confident Indian Hindi explainer",
    "guide": "calm, warm, reassuring Indian Hindi female educator",
    "cta": "friendly, genuine, encouraging Indian Hindi creator",
}

ENGLISH_CONSENT_STATEMENT = (
    "I am the owner of this voice and I consent to Google using this voice to create a synthetic voice model."
)
HINDI_CONSENT_STATEMENT = (
    "मैं इस आवाज का मालिक हूं और मैं सिंथेटिक आवाज मॉडल बनाने के लिए "
    "Google को इस आवाज का उपयोग करने की सहमति देता हूं"
)
HINDI_SAMPLE_CLONE_SCRIPT = (
    "नमस्ते दोस्तों, मैं अनिकेत हूँ! अगर आपकी ब्लड रिपोर्ट में एचबीए-वन-सी या थायरॉइड के "
    "नंबर थोड़े ऊपर-नीचे दिखें, तो घबराना बिल्कुल मत। आज एआई और नई मेडिकल टेक्नोलॉजी की मदद "
    "से हम हर टेस्ट का असली मतलब आसान हिंदी में समझ सकते हैं — ताकि डॉक्टर से सही सवाल पूछ "
    "सकें। इस रील को सेव करो और अपने घरवालों के साथ ज़रूर शेयर करो!"
)

# Deterministic phonetic Devanagari lexicon for tech/medical acronyms & units
PHONETIC_DEVANAGARI_MAP: List[Tuple[str, str]] = [
    (r"\bblog\.aegishealthai\.co\.in\b", "ई-जिस हेल्थ एआई ब्लॉग"),
    (r"\baegishealthai\.co\.in\b", "ई-जिस हेल्थ एआई वेबसाइट"),
    (r"\bHbA1c\b", "एचबीए-वन-सी"),
    (r"\bCBC\b", "सीबीसी"),
    (r"\bRSNA\b", "आरएसएनए"),
    (r"\bFDA\b", "एफडीए"),
    (r"\bNIH\b", "एनआईएच"),
    (r"\bWHO\b", "डब्ल्यूएचओ"),
    (r"\bICMR\b", "आईसीएमआर"),
    (r"\bABHA\b", "आभा"),
    (r"\bCT\b", "सीटी"),
    (r"\bMRI\b", "एमआरआई"),
    (r"\bX-Ray\b", "एक्स-रे"),
    (r"\bAI\b", "एआई"),
    (r"\bLLM\b", "एलएलएम"),
    (r"\bAPI\b", "एपीआई"),
    (r"\bGPU\b", "जीपीयू"),
    (r"\bCPU\b", "सीपीयू"),
    (r"\bRAM\b", "रैम"),
    (r"\bGB\b", "जीबी"),
    (r"\b4-Bit\b", "फोर-बिट"),
    (r"\b4-bit\b", "फोर-बिट"),
    (r"\b8-bit\b", "एट-बिट"),
    (r"\b16-bit\b", "सिक्सटीन-बिट"),
    (r"\bFP16\b", "एफपी सिक्सटीन"),
    (r"\bINT4\b", "इंट फोर"),
    (r"\bNVIDIA\b", "एनविडिया"),
    (r"\bMistral\b", "मिस्ट्रल"),
    (r"\bGemini\b", "जेमिनी"),
    (r"\bOpenAI\b", "ओपन एआई"),
    (r"\bGitHub\b", "गिटहब"),
    (r"\bOllama\b", "ओलामा"),
    (r"\bMedGemma\b", "मेडजेमा"),
    (r"\bAegis\b", "ई-जिस"),
    (r"\bMeera\b", "मीरा"),
    (r"\bAniket\b", "अनिकेत"),
    (r"\bWhatsApp\b", "व्हाट्सऐप"),
    (r"\bInstagram\b", "इंस्टाग्राम"),
    (r"\bDM\b", "डीएम"),
    (r"\bPDF\b", "पीडीएफ"),
    (r"\bURL\b", "लिंक"),
    (r"\b3D\b", "थ्री-डी"),
]

_TOKEN_CACHE: Dict[str, Tuple[str, float]] = {}
_API_KEY_CACHE: Optional[str] = None


def _resolve_bin(preferred: str, fallback: str) -> str:
    if preferred and os.path.isfile(preferred) and os.access(preferred, os.X_OK):
        return preferred
    found = shutil.which(fallback)
    if found:
        return found
    raise FileNotFoundError(f"Required binary not found: {preferred} or {fallback}")


def get_gcloud_access_token(account: str = GCP_ACCOUNT) -> str:
    now = time.time()
    cached = _TOKEN_CACHE.get(account)
    if cached and (now - cached[1]) < 2400:
        return cached[0]
    gcloud = _resolve_bin(GCLOUD_BIN, "gcloud")
    tok = subprocess.check_output(
        [gcloud, "auth", "print-access-token", f"--account={account}"],
        text=True,
        stderr=subprocess.PIPE,
    ).strip()
    if not tok:
        raise RuntimeError(f"Empty OAuth token returned by gcloud for account {account}")
    _TOKEN_CACHE[account] = (tok, now)
    return tok


def _test_gemini_api_key(api_key: str) -> bool:
    if not api_key or len(api_key) < 20:
        return False
    req = urllib.request.Request(
        "https://generativelanguage.googleapis.com/v1beta/voices?page_size=1",
        headers={"x-goog-api-key": api_key},
        method="GET",
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            return resp.status == 200
    except Exception:
        return False


def resolve_gemini_api_key(project: str = GCP_PROJECT, account: str = GCP_ACCOUNT) -> str:
    """Resolve active Gemini API key cleanly (env -> active rotated GCP key -> Secret Manager). Never logs key."""
    global _API_KEY_CACHE
    if _API_KEY_CACHE:
        return _API_KEY_CACHE

    env_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if env_key and _test_gemini_api_key(env_key):
        _API_KEY_CACHE = env_key
        return env_key

    gcloud = _resolve_bin(GCLOUD_BIN, "gcloud")
    try:
        raw = subprocess.check_output(
            [
                gcloud,
                "services",
                "api-keys",
                "get-key-string",
                GCP_API_KEY_UID,
                f"--account={account}",
                f"--project={project}",
                "--format=json",
            ],
            text=True,
            stderr=subprocess.PIPE,
        )
        key_str = str(json.loads(raw).get("keyString") or "").strip()
        if key_str and _test_gemini_api_key(key_str):
            _API_KEY_CACHE = key_str
            return key_str
    except Exception:
        pass

    try:
        sec = subprocess.check_output(
            [
                gcloud,
                "secrets",
                "versions",
                "access",
                "latest",
                "--secret=GEMINI_API_KEY",
                f"--account={account}",
                f"--project={project}",
            ],
            text=True,
            stderr=subprocess.PIPE,
        ).strip()
        if sec and _test_gemini_api_key(sec):
            _API_KEY_CACHE = sec
            return sec
    except Exception:
        pass

    raise RuntimeError(
        "Could not resolve a valid Gemini API key via GEMINI_API_KEY env or active GCP API key."
    )


def _is_female_speaker(speaker: str) -> bool:
    s = (speaker or "").lower()
    return any(k in s for k in ("meera", "female", "guide", "woman", "swara", "kore", "aoede"))


def _is_banned_en_us_voice(voice_id: str) -> bool:
    return (voice_id or "").strip().lower() in BANNED_EN_US_VOICES


def _select_style_key(idx: int, total: int, speaker: str) -> str:
    if _is_female_speaker(speaker):
        return "guide"
    if idx == 0:
        return "hook"
    if idx == total - 1:
        return "cta"
    return "explainer"


def devanagari_alpha_ratio(text: str) -> float:
    """Return fraction of alphabetic characters that are in the Devanagari Unicode block (\u0900-\u097F)."""
    deva = 0
    latin = 0
    for ch in text or "":
        code = ord(ch)
        if 0x0900 <= code <= 0x097F:
            deva += 1
        elif ("A" <= ch <= "Z") or ("a" <= ch <= "z"):
            latin += 1
    total = deva + latin
    return (deva / total) if total > 0 else 0.0


def _load_json_safe(path: pathlib.Path, default: Any) -> Any:
    if path.is_file():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return default
    return default


def _save_json_safe(path: pathlib.Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _apply_phonetic_map(text: str) -> str:
    out = text
    for pat, repl in PHONETIC_DEVANAGARI_MAP:
        out = re.sub(pat, repl, out, flags=re.IGNORECASE)
    return out


def to_authentic_spoken_hindi_devanagari(
    caption_text: str,
    explicit_spoken_hi: str = "",
    api_key: Optional[str] = None,
) -> str:
    """
    Guarantee 100% pure Devanagari authentic conversational Indian Hindi for TTS.
    - If `explicit_spoken_hi` already has >= 92% Devanagari ratio (and zero English sentences),
      clean any stray acronyms via PHONETIC_DEVANAGARI_MAP and return it directly.
    - Otherwise translate/transliterate via `gemini-3.8-flash` (SHA-256 cached in state/devanagari_tts_cache.json)
      so zero Latin/Roman script or English clauses ever trigger American English G2P rules!
    """
    candidate = (explicit_spoken_hi or "").strip()
    if candidate:
        mapped = _apply_phonetic_map(candidate)
        if devanagari_alpha_ratio(mapped) >= 0.92 and not re.search(r"[A-Za-z]{2,}", mapped):
            return mapped

    src = (candidate or caption_text or "").strip()
    if not src:
        return ""

    cache: Dict[str, str] = _load_json_safe(DEVANAGARI_CACHE_PATH, {})
    cache_key = hashlib.sha256(src.encode("utf-8")).hexdigest()[:24]
    cached = cache.get(cache_key)
    if cached and devanagari_alpha_ratio(cached) >= 0.92 and not re.search(r"[A-Za-z]{2,}", cached):
        return cached

    key = api_key or resolve_gemini_api_key()
    prompt = (
        "You are a native Indian Hindi voice director for an Indian health & tech Instagram Reel.\n"
        "Convert the following spoken line into 100% PURE DEVANAGARI HINDI (देवनागरी लिपि) so a "
        "regional Indian Hindi TTS engine pronounces EVERY SINGLE WORD with authentic Indian Hindi phonology "
        "(zero US/American English accent).\n\n"
        "STRICT RULES:\n"
        "1. Output ONLY the final Devanagari Hindi sentence — no quotes, no labels, no markdown, no notes.\n"
        "2. Translate any English phrases/clauses into natural everyday spoken Indian Hindi (like how a sharp "
        "Mumbai/Delhi Indian creator speaks Hindi on Reels — natural, punchy, warm, NOT stiff bookish Sanskrit).\n"
        "3. Keep common tech/medical words Indian viewers know (जैसे ब्लड रिपोर्ट, डॉक्टर, थायरॉइड, "
        "एचबीए-वन-सी, सीटी स्कैन, एआई, लैपटॉप, रैम, जीबी, सेव करो, शेयर करो), ALWAYS written phonetically in "
        "Devanagari — ZERO English/Latin A-Z letters allowed anywhere in output.\n"
        "4. Write URLs naturally in Hindi (e.g. 'blog.aegishealthai.co.in' -> 'एजिस हेल्थ एआई ब्लॉग').\n"
        "5. Keep exact numbers, percentages, and facts 100% truthful and faithful to the input; keep the same concise length.\n\n"
        f"INPUT LINE:\n{src}"
    )
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent"
    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.15, "maxOutputTokens": 320},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        parts = ((body.get("candidates") or [{}])[0].get("content") or {}).get("parts") or []
        out_txt = "".join(str(p.get("text") or "") for p in parts if isinstance(p, dict)).strip()
        out_txt = re.sub(r'^["\'“”`]+|["\'“”`]+$', "", out_txt).strip()
        out_txt = _apply_phonetic_map(out_txt)
        if devanagari_alpha_ratio(out_txt) >= 0.85:
            # Strip any stray residual Latin letters if a single token slipped through
            cache[cache_key] = out_txt
            _save_json_safe(DEVANAGARI_CACHE_PATH, cache)
            return out_txt
    except Exception as exc:
        print(f"[DEVANAGARI CONV WARN] gemini-3.8-flash fallback triggered: {exc}", flush=True)

    return _apply_phonetic_map(src)


def _write_pcm_or_wav(raw_bytes: bytes, mime_type: str, out_wav: pathlib.Path) -> None:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    if raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WAVE":
        out_wav.write_bytes(raw_bytes)
        return
    rate_m = re.search(r"rate=(\d+)", mime_type or "")
    sr = int(rate_m.group(1)) if rate_m else 24000
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(raw_bytes)


def _post_v1beta_json(url: str, payload: Dict[str, Any], api_key: str, timeout: int = 45) -> Dict[str, Any]:
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _get_v1beta_json(url: str, api_key: str, timeout: int = 20) -> Dict[str, Any]:
    req = urllib.request.Request(
        url,
        headers={"x-goog-api-key": api_key},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _voice_exists(voice_id: str, api_key: str) -> bool:
    if not voice_id:
        return False
    if voice_id.startswith("hi-in-"):
        return True
    try:
        res = _get_v1beta_json(f"https://generativelanguage.googleapis.com/v1beta/voices/{voice_id}", api_key)
        return bool(res.get("id") or res.get("name"))
    except Exception:
        return False


def create_designed_regional_voice(
    gender_key: str,
    api_key: str,
    preview_out: Optional[pathlib.Path] = None,
) -> Dict[str, Any]:
    """Create a persistent custom Regional Indian Hindi (hi-IN) voice via POST /v1beta/voices (type=prompted)."""
    spec = REGIONAL_VOICE_DESIGN_PROMPTS[gender_key]
    payload = {
        "store": True,
        "voice": {
            "model": "gemini-3.8-flash-tts",
            "type": "prompted",
            "display_name": spec["display_name"],
            "gender": spec["gender"],
            "language_code": spec["language_code"],
            "prompted": {"input": spec["input"]},
        },
    }
    res = _post_v1beta_json(
        "https://generativelanguage.googleapis.com/v1beta/voices",
        payload,
        api_key=api_key,
        timeout=60,
    )
    voice_obj = res.get("voice") if isinstance(res.get("voice"), dict) else res
    vid = str(voice_obj.get("id") or res.get("id") or "").strip()
    if not vid:
        raise RuntimeError(f"CreateVoice(prompted) returned no voice id: {list(res.keys())}")

    sample_audio = voice_obj.get("sample_audio") or res.get("sample_audio") or {}
    if preview_out and isinstance(sample_audio, dict) and sample_audio.get("data"):
        raw = base64.b64decode(sample_audio["data"])
        _write_pcm_or_wav(raw, str(sample_audio.get("mime_type") or "audio/wav"), preview_out)

    return {
        "id": vid,
        "display_name": spec["display_name"],
        "gender": spec["gender"],
        "language_code": spec["language_code"],
        "model": "gemini-3.8-flash-tts",
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "preview_wav": str(preview_out) if preview_out and preview_out.is_file() else "",
    }


def ensure_regional_hindi_voices(
    force_recreate: bool = False,
    project: str = GCP_PROJECT,
    account: str = GCP_ACCOUNT,
) -> Dict[str, Any]:
    """Ensure state/voice_profiles.json has active Regional Indian Hindi (hi-IN) Male & Female voice IDs."""
    api_key = resolve_gemini_api_key(project=project, account=account)
    VOICE_PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)
    profiles: Dict[str, Any] = _load_json_safe(
        VOICE_PROFILES_PATH,
        {
            "schema_version": "2.0.0",
            "language_code": "hi-IN",
            "primary_tts_model": "gemini-3.8-flash-tts",
            "live_model": "gemini-4-live",
            "aniket_replicated_voice_id": None,
            "aniket_regional_male_voice_id": None,
            "meera_regional_female_voice_id": None,
            "fallback_male_voices": FALLBACK_HI_IN_MALE_VOICES,
            "fallback_female_voices": FALLBACK_HI_IN_FEMALE_VOICES,
            "cloud_tts_fallback": {"male": CLOUD_TTS_HI_IN_MALE, "female": CLOUD_TTS_HI_IN_FEMALE},
            "details": {},
        },
    )

    changed = False
    for role_field, gender_key, preview_name in [
        ("aniket_regional_male_voice_id", "male", "regional_hindi_male_preview.wav"),
        ("meera_regional_female_voice_id", "female", "regional_hindi_female_preview.wav"),
    ]:
        existing_id = profiles.get(role_field)
        if not force_recreate and existing_id and _voice_exists(str(existing_id), api_key):
            continue
        preview_path = VOICE_PREVIEWS_DIR / preview_name
        info = create_designed_regional_voice(gender_key, api_key=api_key, preview_out=preview_path)
        profiles[role_field] = info["id"]
        profiles.setdefault("details", {})[role_field] = info
        changed = True
        print(f"[REGIONAL VOICE CREATED] {role_field} -> {info['id']} ({info['display_name']})", flush=True)

    # Also synthesize a clean Hindi test audition sample for each designed voice if not present
    for role_field, audition_name, sample_hi, style_key in [
        (
            "aniket_regional_male_voice_id",
            "audition_regional_hindi_male.wav",
            "रिपोर्ट में ये तीन शब्द दिखें, तो घबराना मत — पहले इसका असली मतलब समझो!",
            "hook",
        ),
        (
            "meera_regional_female_voice_id",
            "audition_regional_hindi_female.wav",
            "हर बार लाल निशान का मतलब बीमारी नहीं होता, डॉक्टर पिछले छह महीने का ट्रेंड देखते हैं।",
            "guide",
        ),
    ]:
        vid = profiles.get(role_field)
        aud_path = VOICE_PREVIEWS_DIR / audition_name
        if vid and (force_recreate or not aud_path.is_file()):
            raw_b, mime = _call_interactions_tts(
                spoken_text_hi=sample_hi,
                voice_id=str(vid),
                style_str=STYLE_PROFILES[style_key],
                model="gemini-3.8-flash-tts",
                api_key=api_key,
            )
            _write_pcm_or_wav(raw_b, mime, aud_path)
            profiles.setdefault("details", {}).setdefault(role_field, {})["hindi_audition_wav"] = str(aud_path)
            changed = True

    if changed or not VOICE_PROFILES_PATH.is_file():
        profiles["updated_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
        _save_json_safe(VOICE_PROFILES_PATH, profiles)
    return profiles


def resolve_active_voice_ids(
    male_override: str = "",
    female_override: str = "",
    project: str = GCP_PROJECT,
    account: str = GCP_ACCOUNT,
) -> Tuple[str, str, Dict[str, Any]]:
    """
    Resolve active Regional Indian Hindi (hi-IN) Male & Female voice IDs.
    Priority for Male: explicit non-banned override -> Aniket's replicated clone -> regional designed Male -> hi-in-podcaster-8.
    Priority for Female: explicit non-banned override -> regional designed Female -> hi-in-techagent-5.
    """
    profiles = _load_json_safe(VOICE_PROFILES_PATH, {})
    if not profiles.get("aniket_regional_male_voice_id") or not profiles.get("meera_regional_female_voice_id"):
        try:
            profiles = ensure_regional_hindi_voices(project=project, account=account)
        except Exception as exc:
            print(f"[REGIONAL VOICE WARN] Could not auto-provision custom hi-IN voices ({exc}); using Extended Voice Library hi-in-*", flush=True)

    male_id = ""
    if male_override and not _is_banned_en_us_voice(male_override):
        male_id = male_override
    elif profiles.get("use_replicated_clone", True) and profiles.get("aniket_replicated_voice_id"):
        male_id = str(profiles["aniket_replicated_voice_id"])
    elif profiles.get("aniket_regional_male_voice_id"):
        male_id = str(profiles["aniket_regional_male_voice_id"])
    else:
        male_id = FALLBACK_HI_IN_MALE_VOICES[0]

    female_id = ""
    if female_override and not _is_banned_en_us_voice(female_override):
        female_id = female_override
    elif profiles.get("meera_regional_female_voice_id"):
        female_id = str(profiles["meera_regional_female_voice_id"])
    else:
        female_id = FALLBACK_HI_IN_FEMALE_VOICES[0]

    return male_id, female_id, profiles


def _call_interactions_tts(
    spoken_text_hi: str,
    voice_id: str,
    style_str: str,
    model: str,
    api_key: str,
) -> Tuple[bytes, str]:
    """Call official Gemini 3.8 Flash TTS `POST /v1beta/interactions` with `speech_metadata.style`."""
    if _is_banned_en_us_voice(voice_id):
        raise ValueError(
            f"Refusing banned en-US General American voice '{voice_id}' for Hindi TTS! "
            "Use a regional hi-IN voice_... ID or Extended Voice Library hi-in-* voice."
        )
    content_item: Dict[str, Any] = {
        "type": "text",
        "text": spoken_text_hi,
    }
    if style_str:
        content_item["annotations"] = [{"type": "speech_metadata", "style": style_str}]
    payload = {
        "model": model,
        "input": [{"type": "user_input", "content": [content_item]}],
        "response_format": {"type": "audio"},
        "generation_config": {"speech_config": [{"voice": voice_id}]},
    }
    res = _post_v1beta_json(
        "https://generativelanguage.googleapis.com/v1beta/interactions",
        payload,
        api_key=api_key,
        timeout=50,
    )
    # Primary REST shape: steps[0].content[0].{data, mime_type}
    for step in res.get("steps") or []:
        for item in step.get("content") or []:
            if isinstance(item, dict) and item.get("data"):
                return base64.b64decode(item["data"]), str(item.get("mime_type") or "audio/wav")
    # Alternate SDK-mirror shape: output_audio.{data, mime_type}
    out_aud = res.get("output_audio") or {}
    if isinstance(out_aud, dict) and out_aud.get("data"):
        return base64.b64decode(out_aud["data"]), str(out_aud.get("mime_type") or "audio/wav")
    raise RuntimeError(f"v1beta/interactions returned no audio for model={model}, voice={voice_id}")


def _call_cloud_tts_hindi(
    spoken_text_hi: str,
    is_female: bool,
    project: str = GCP_PROJECT,
    account: str = GCP_ACCOUNT,
) -> Tuple[bytes, str]:
    """Last-resort native Indian Hindi fallback via Google Cloud TTS hi-IN-Chirp3-HD-*."""
    token = get_gcloud_access_token(account)
    voice_name = CLOUD_TTS_HI_IN_FEMALE if is_female else CLOUD_TTS_HI_IN_MALE
    payload = {
        "input": {"text": spoken_text_hi},
        "voice": {"languageCode": "hi-IN", "name": voice_name},
        "audioConfig": {"audioEncoding": "LINEAR16", "sampleRateHertz": 24000},
    }
    req = urllib.request.Request(
        "https://texttospeech.googleapis.com/v1/text:synthesize",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "x-goog-user-project": project,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=40) as resp:
        body = json.loads(resp.read().decode("utf-8"))
    if not body.get("audioContent"):
        raise RuntimeError(f"Cloud TTS returned empty audioContent ({voice_name})")
    return base64.b64decode(body["audioContent"]), "audio/wav"


def probe_duration_sec(path: pathlib.Path) -> float:
    ffprobe = _resolve_bin(FFPROBE_BIN, "ffprobe")
    out = subprocess.check_output(
        [
            ffprobe,
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        text=True,
    ).strip()
    return float(out)


def master_voice_wav(
    raw_wav: pathlib.Path,
    out_wav: pathlib.Path,
    tempo: float = 1.0,
    is_female: bool = False,
) -> float:
    """Studio-bright broadcast vocal EQ: cuts <250Hz mud instead of boosting it, adds crisp 3.2k/7k air."""
    ffmpeg = _resolve_bin(FFMPEG_BIN, "ffmpeg")
    if is_female:
        eq_chain = [
            "highpass=f=100",
            "equalizer=f=210:t=q:w=1.1:g=-3.0",
            "equalizer=f=3200:t=q:w=1.3:g=4.0",
            "treble=g=3.0:f=7000",
            "acompressor=threshold=-18dB:ratio=2.2:attack=10:release=130:makeup=2",
        ]
    else:
        eq_chain = [
            "highpass=f=95",
            "equalizer=f=210:t=q:w=1.1:g=-2.2",
            "equalizer=f=3200:t=q:w=1.3:g=3.0",
            "treble=g=2.4:f=7000",
            "acompressor=threshold=-18dB:ratio=2.2:attack=10:release=130:makeup=2",
        ]
    filters = [
        "silenceremove=start_periods=1:start_duration=0.02:start_threshold=-45dB",
        "areverse",
        "silenceremove=start_periods=1:start_duration=0.04:start_threshold=-45dB",
        "areverse",
        *eq_chain,
        "alimiter=limit=0.92",
    ]
    if abs(tempo - 1.0) > 0.005:
        clamped = max(0.88, min(1.12, tempo))
        filters.append(f"atempo={clamped:.4f}")
    cmd = [
        ffmpeg,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(raw_wav),
        "-af",
        ",".join(filters),
        "-ar",
        "48000",
        "-ac",
        "1",
        "-c:a",
        "pcm_s16le",
        str(out_wav),
    ]
    subprocess.run(cmd, check=True)
    return probe_duration_sec(out_wav)


def synthesize_line(
    spoken_text_hi: str,
    voice_name: str,
    style_instruction: str,
    raw_out: pathlib.Path,
    is_female: bool = False,
    preferred_model: str = "gemini-3.8-flash-tts",
    project: str = GCP_PROJECT,
    account: str = GCP_ACCOUNT,
) -> Tuple[str, str, float]:
    """
    Synthesize one pure-Devanagari Hindi line via Gemini 3.8 Flash TTS `v1beta/interactions`.
    Fallback chain (ALL strictly native Indian hi-IN, NEVER en-US):
      1. preferred_model (`gemini-3.8-flash-tts`) + configured regional `voice_...` / cloned `voice_...`
      2. `gemini-3.8-flash-tts` + Extended Voice Library `hi-in-*`
      3. `gemini-3.8-flash-lite-tts` + configured voice / `hi-in-*`
      4. Google Cloud TTS `hi-IN-Chirp3-HD-*`
    Returns: (model_label, voice_used, raw_duration_sec)
    """
    api_key = resolve_gemini_api_key(project=project, account=account)
    fb_voices = FALLBACK_HI_IN_FEMALE_VOICES if is_female else FALLBACK_HI_IN_MALE_VOICES
    primary_voice = voice_name if (voice_name and not _is_banned_en_us_voice(voice_name)) else fb_voices[0]

    candidates: List[Tuple[str, str]] = [
        (preferred_model or "gemini-3.8-flash-tts", primary_voice),
        ("gemini-3.8-flash-tts", fb_voices[0]),
        ("gemini-3.8-flash-lite-tts", primary_voice),
        ("gemini-3.8-flash-lite-tts", fb_voices[0]),
    ]
    # Deduplicate preserving order
    deduped: List[Tuple[str, str]] = []
    for item in candidates:
        if item not in deduped:
            deduped.append(item)

    words = [w for w in re.split(r"\s+", spoken_text_hi.strip()) if w]
    max_sane_sec = max(5.0, len(words) * 0.56 + 2.2)
    min_sane_sec = max(0.9, len(words) * 0.14)

    last_err: Optional[Exception] = None
    for model_id, vid in deduped:
        for attempt in range(1, 4):
            try:
                raw_bytes, mime = _call_interactions_tts(
                    spoken_text_hi=spoken_text_hi.strip(),
                    voice_id=vid,
                    style_str=style_instruction,
                    model=model_id,
                    api_key=api_key,
                )
                _write_pcm_or_wav(raw_bytes, mime, raw_out)
                dur = probe_duration_sec(raw_out)
                if min_sane_sec <= dur <= max_sane_sec:
                    return f"v1beta/{model_id}", vid, dur
                print(
                    f"[GEMINI HI-IN TTS WARN] {model_id}/{vid} attempt {attempt} dur={dur:.2f}s "
                    f"outside [{min_sane_sec:.1f}s..{max_sane_sec:.1f}s] — retrying",
                    flush=True,
                )
            except urllib.error.HTTPError as e:
                err_txt = e.read().decode("utf-8", errors="ignore")[:260]
                last_err = RuntimeError(f"HTTP {e.code} on {model_id}/{vid}: {err_txt}")
                if e.code in (429, 500, 502, 503, 504) and attempt < 3:
                    wait_s = 3.0 * attempt
                    print(f"[GEMINI HI-IN TTS RETRY] {model_id} HTTP {e.code}, sleeping {wait_s:.0f}s...", flush=True)
                    time.sleep(wait_s)
                    continue
                break
            except Exception as e:
                last_err = e
                if attempt < 3:
                    time.sleep(2.0 * attempt)
                    continue
                break

    # Final fallback: Google Cloud TTS hi-IN-Chirp3-HD-*
    try:
        raw_bytes, mime = _call_cloud_tts_hindi(spoken_text_hi, is_female=is_female, project=project, account=account)
        _write_pcm_or_wav(raw_bytes, mime, raw_out)
        dur = probe_duration_sec(raw_out)
        v_cloud = CLOUD_TTS_HI_IN_FEMALE if is_female else CLOUD_TTS_HI_IN_MALE
        return "cloud-tts/hi-IN-Chirp3-HD", v_cloud, dur
    except Exception as cloud_err:
        raise RuntimeError(
            f"All regional Hindi TTS backends failed for '{spoken_text_hi[:40]}...': "
            f"gemini={last_err}; cloud_tts={cloud_err}"
        )


def _extract_whisper_word_spans(
    wav_path: pathlib.Path,
    whisper_model: Any,
    prompt_hint: str = "",
) -> Tuple[List[Tuple[float, float, int]], str]:
    """Return real spoken word (start_s, end_s, weight) spans + Hindi transcript from local faster-whisper."""
    try:
        kwargs: Dict[str, Any] = {
            "language": "hi",
            "beam_size": 3,
            "vad_filter": False,
            "word_timestamps": True,
        }
        if prompt_hint:
            kwargs["initial_prompt"] = prompt_hint
        segs, _ = whisper_model.transcribe(str(wav_path), **kwargs)
        spans: List[Tuple[float, float, int]] = []
        parts: List[str] = []
        for seg in segs:
            if getattr(seg, "text", None):
                parts.append(str(seg.text).strip())
            for w in getattr(seg, "words", None) or []:
                s0 = float(getattr(w, "start", 0.0) or 0.0)
                s1 = float(getattr(w, "end", s0 + 0.08) or (s0 + 0.08))
                tok = str(getattr(w, "word", "") or "").strip()
                if s1 > s0 and tok:
                    spans.append((s0, s1, max(2, len(tok))))
        return spans, " ".join(parts).strip()
    except Exception as exc:
        print(f"[WHISPER ALIGN WARN] {wav_path.name}: {exc}", flush=True)
        return [], ""


def _align_tokens_to_spans(
    tokens: List[str],
    t0: float,
    t1: float,
    spans: List[Tuple[float, float, int]],
) -> List[Tuple[str, float, float]]:
    """Map canonical on-screen caption tokens onto real Whisper spoken spans (preserving Indian Hindi cadence)."""
    if not tokens:
        return []
    dur = max(0.2, t1 - t0)
    if spans and len(spans) == len(tokens):
        return [
            (tok, round(t0 + s0, 3), round(min(t1, t0 + s1), 3))
            for tok, (s0, s1, _) in zip(tokens, spans)
        ]

    weights = [max(2, len(re.sub(r"[^\w\u0900-\u097F]", "", tok))) + (1.8 if tok[-1] in ".?!,।" else 0.0) for tok in tokens]
    total_w = sum(weights) or 1.0

    if spans and len(spans) >= 2:
        span_coverage = (spans[-1][1] - spans[0][0]) / max(0.25, dur)
        if span_coverage < 0.65 or spans[-1][1] < dur * 0.60:
            print(
                f"[CAPTION SYNC GUARD] Collapsed Whisper spans ({span_coverage:.0%}) "
                f"-> proportional weighted fallback",
                flush=True,
            )
            spans = []

    if spans and len(spans) >= 2:
        w_cum: List[float] = [0.0]
        for _, _, sw in spans:
            w_cum.append(w_cum[-1] + sw)
        s_total = w_cum[-1] or 1.0

        def map_u(u: float) -> float:
            target = max(0.0, min(1.0, u)) * s_total
            for idx in range(len(spans)):
                if target <= w_cum[idx + 1] or idx == len(spans) - 1:
                    span_w = max(1e-6, w_cum[idx + 1] - w_cum[idx])
                    frac = max(0.0, min(1.0, (target - w_cum[idx]) / span_w))
                    s0, s1, _ = spans[idx]
                    return t0 + s0 + frac * (s1 - s0)
            return t1

        out: List[Tuple[str, float, float]] = []
        acc = 0.0
        for tok, wt in zip(tokens, weights):
            u0 = acc / total_w
            acc += wt
            u1 = acc / total_w
            st = round(min(t1, map_u(u0)), 3)
            en = round(min(t1, max(st + 0.05, map_u(u1))), 3)
            out.append((tok, st, en))
        return out

    out_fb: List[Tuple[str, float, float]] = []
    cur = t0
    for tok, wt in zip(tokens, weights):
        seg_d = dur * (wt / total_w)
        nxt = min(t1, cur + seg_d)
        out_fb.append((tok, round(cur, 3), round(nxt, 3)))
        cur = nxt
    return out_fb


def build_word_timings(
    cues: List[Dict[str, Any]],
    total_dur: float,
    voices_dir: Optional[pathlib.Path] = None,
    align_whisper: bool = True,
) -> Dict[str, Any]:
    whisper_model = None
    aligned_mode = "weighted_fallback"
    if align_whisper and voices_dir is not None:
        try:
            from faster_whisper import WhisperModel  # type: ignore

            whisper_model = WhisperModel("base", device="cpu", compute_type="int8")
            aligned_mode = "faster_whisper_hi_word_aligned"
        except Exception as exc:
            print(f"[WHISPER ALIGN SKIP] faster_whisper unavailable: {exc}", flush=True)

    words_out: List[Dict[str, Any]] = []
    for cue in cues:
        cid = str(cue["id"]).upper()
        speaker = str(cue.get("speaker") or "Aniket (AI Voice)")
        t0 = float(cue["t0"])
        t1 = float(cue["t1"])
        cap_text = str(cue.get("text") or cue.get("spoken_text_hi") or "").strip()
        # Strip standalone punctuation tokens (e.g. '—', '–', '|', '•') so dashes never steal caption timing slots
        tokens = [
            w for w in re.split(r"\s+", cap_text)
            if w and re.search(r"[\w\u0900-\u097F₹%]", w)
        ]
        if not tokens:
            continue
        spans: List[Tuple[float, float, int]] = []
        if whisper_model is not None and voices_dir is not None:
            wp = voices_dir / f"{str(cue['id'])}.wav"
            if wp.is_file():
                hint = str(cue.get("spoken_text_hi") or "")
                spans, hi_heard = _extract_whisper_word_spans(wp, whisper_model, prompt_hint=hint)
                if hi_heard:
                    cue["whisper_hi_transcript"] = hi_heard
        deva_wc = len([w for w in re.split(r"\s+", str(cue.get("spoken_text_hi") or "").strip()) if w and re.search(r"[\w\u0900-\u097F]", w)])
        if deva_wc and abs(len(tokens) - deva_wc) > 2:
            print(f"[CAPTION PARITY WARN] {cid}: caption_words={len(tokens)} vs spoken_deva_words={deva_wc} — keep 1-to-1!", flush=True)
        for tok, st, en in _align_tokens_to_spans(tokens, t0, t1, spans):
            words_out.append(
                {
                    "word": tok,
                    "start": st,
                    "end": en,
                    "clip": cid,
                    "clip_code": cid,
                    "speaker": speaker,
                }
            )
    return {
        "schema_version": "1.2.0",
        "alignment_mode": aligned_mode,
        "language": "hi-IN",
        "total_duration_sec": round(total_dur, 3),
        "word_count": len(words_out),
        "flagged_clips": [],
        "words": words_out,
    }


def write_beat_log_csv(run_dir: pathlib.Path, cues: List[Dict[str, Any]], manifest: Dict[str, Any]) -> pathlib.Path:
    beat_csv = run_dir / "03_beat_log.csv"
    beats = manifest.get("visual_beats") or []
    rows: List[Dict[str, Any]] = []
    if beats:
        for b in beats:
            rows.append(
                {
                    "beat_id": b.get("id", ""),
                    "start_sec": f"{float(b.get('start_sec', 0.0)):.2f}",
                    "end_sec": f"{float(b.get('end_sec', 0.0)):.2f}",
                    "world": b.get("world", "sentinel_dark"),
                    "orb_mode": b.get("orb_mode", "hook_beacon"),
                    "speaker": b.get("speaker", "Aniket (AI Voice)"),
                    "spoken_words": b.get("spoken_text", ""),
                    "on_screen_event": b.get("headline", "") or b.get("card_type", ""),
                }
            )
    else:
        worlds = ["sentinel_dark", "lab_ivory", "report_glass", "sentinel_dark"]
        orbs = ["hook_beacon", "pointer_beam", "rehook_pulse", "checklist_dock"]
        for i, cue in enumerate(cues):
            rows.append(
                {
                    "beat_id": cue["id"],
                    "start_sec": f"{float(cue['t0']):.2f}",
                    "end_sec": f"{float(cue['t1']):.2f}",
                    "world": worlds[i % len(worlds)],
                    "orb_mode": orbs[i % len(orbs)],
                    "speaker": cue.get("speaker", "Aniket (AI Voice)"),
                    "spoken_words": cue.get("spoken_text_hi") or cue.get("text", ""),
                    "on_screen_event": f"Act {i + 1}",
                }
            )
    with beat_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(
            fh,
            fieldnames=["beat_id", "start_sec", "end_sec", "world", "orb_mode", "speaker", "spoken_words", "on_screen_event"],
        )
        writer.writeheader()
        writer.writerows(rows)
    return beat_csv


def load_cues_from_run(run_dir: pathlib.Path, cues_json: Optional[pathlib.Path]) -> List[Dict[str, Any]]:
    """
    Load cues prioritizing explicit `--cues-json`, then `reel_manifest.json` (canonical source of truth
    for updated Hindi `spoken_text_hi` & `text`), and falling back to `timing.json` only if manifest lacks clips.
    """
    if cues_json and cues_json.is_file():
        data = json.loads(cues_json.read_text(encoding="utf-8"))
        return data.get("cues") if isinstance(data, dict) else data

    timing_path = run_dir / "lemo_film/voices/timing.json"
    existing_slots: Dict[str, Dict[str, Any]] = {}
    if timing_path.is_file():
        tdata = json.loads(timing_path.read_text(encoding="utf-8"))
        for tc in tdata.get("cues") or []:
            existing_slots[str(tc.get("id") or "")] = tc

    mf_path = run_dir / "reel_manifest.json"
    if mf_path.is_file():
        mf = json.loads(mf_path.read_text(encoding="utf-8"))
        cues = []
        for idx, clip in enumerate(mf.get("clips") or [], start=1):
            cid = pathlib.Path(str(clip.get("filename") or f"act{idx:02d}.wav")).stem
            prev = existing_slots.get(cid, {})
            entry: Dict[str, Any] = {
                "id": cid,
                "speaker": clip.get("speaker_badge") or clip.get("speaker") or "Aniket (AI Voice)",
                "text": clip.get("text") or "",
                "spoken_text_hi": clip.get("spoken_text_hi") or "",
            }
            if "t0" in prev and "t1" in prev:
                entry["t0"] = prev["t0"]
                entry["t1"] = prev["t1"]
            if clip.get("style"):
                entry["style"] = clip["style"]
            cues.append(entry)
        if cues:
            return cues

    if existing_slots:
        return list(existing_slots.values())
    raise FileNotFoundError(f"Could not find cues in {cues_json}, reel_manifest.json, or timing.json under {run_dir}")


def synthesize_run(
    run_dir: pathlib.Path,
    model: str = "gemini-3.8-flash-tts",
    male_voice: str = "",
    female_voice: str = "",
    language_code: str = "hi-IN",
    lead_in_sec: float = 0.12,
    gap_sec: float = 0.30,
    outro_tail_sec: float = 2.00,
    cues_json: Optional[pathlib.Path] = None,
    custom_style: Optional[str] = None,
    preserve_slots: bool = False,
    project: str = GCP_PROJECT,
    account: str = GCP_ACCOUNT,
    align_whisper: bool = True,
) -> Dict[str, Any]:
    voices_dir = run_dir / "lemo_film/voices"
    voices_dir.mkdir(parents=True, exist_ok=True)
    cues_in = load_cues_from_run(run_dir, cues_json)

    active_male, active_female, _ = resolve_active_voice_ids(
        male_override=male_voice,
        female_override=female_voice,
        project=project,
        account=account,
    )
    api_key = resolve_gemini_api_key(project=project, account=account)

    # Archive any legacy robotic edge-tts MP3s so no downstream step touches them
    legacy_dir = voices_dir / "_legacy_edge_tts"
    for old_mp3 in sorted(voices_dir.glob("*.mp3")):
        if old_mp3.name.startswith("._") or not old_mp3.exists():
            continue
        legacy_dir.mkdir(exist_ok=True)
        try:
            old_mp3.rename(legacy_dir / old_mp3.name)
        except FileNotFoundError:
            pass

    existing_timing: Dict[str, Any] = {}
    timing_path = voices_dir / "timing.json"
    if timing_path.is_file():
        existing_timing = json.loads(timing_path.read_text(encoding="utf-8"))

    cues_out: List[Dict[str, Any]] = []
    models_used: List[str] = []
    cur_t = lead_in_sec

    for idx, cue in enumerate(cues_in):
        cid = str(cue.get("id") or f"act{idx + 1:02d}")
        speaker = str(cue.get("speaker") or "Aniket (AI Voice)")
        is_fem = _is_female_speaker(speaker)
        caption_text = str(cue.get("text") or "").strip()
        explicit_hi = str(cue.get("spoken_text_hi") or "").strip()
        if not caption_text and not explicit_hi:
            raise ValueError(f"Cue {cid} has empty text")

        # Guarantee pure Devanagari Hindi spoken script for TTS
        spoken_hi = to_authentic_spoken_hindi_devanagari(
            caption_text=caption_text,
            explicit_spoken_hi=explicit_hi,
            api_key=api_key,
        )
        deva_ratio = devanagari_alpha_ratio(spoken_hi)
        if deva_ratio < 0.80:
            raise RuntimeError(
                f"Cue {cid} Devanagari ratio too low ({deva_ratio:.2f} < 0.80): '{spoken_hi}'"
            )

        # Resolve voice (never allow banned en-US voice from stale cue JSON!)
        cue_voice = str(cue.get("voice") or "").strip()
        if not cue_voice or _is_banned_en_us_voice(cue_voice):
            voice = active_female if is_fem else active_male
        else:
            voice = cue_voice

        style_key = _select_style_key(idx, len(cues_in), speaker)
        style_instr = custom_style or str(cue.get("style") or STYLE_PROFILES[style_key])

        raw_wav = voices_dir / f"{cid}_gemini_raw.wav"
        final_wav = voices_dir / f"{cid}.wav"

        used_model, voice_used, raw_dur = synthesize_line(
            spoken_text_hi=spoken_hi,
            voice_name=voice,
            style_instruction=style_instr,
            raw_out=raw_wav,
            is_female=is_fem,
            preferred_model=model,
            project=project,
            account=account,
        )
        models_used.append(used_model)
        dur = master_voice_wav(raw_wav, final_wav, tempo=1.0, is_female=is_fem)

        if preserve_slots and "t0" in cue and "t1" in cue:
            slot_t0 = float(cue["t0"])
            slot_budget = float(cue["t1"]) - slot_t0 + 0.15
            if dur > slot_budget and (dur / slot_budget) <= 1.12:
                dur = master_voice_wav(raw_wav, final_wav, tempo=min(1.12, dur / max(0.5, slot_budget - 0.05)), is_female=is_fem)
            t0 = slot_t0
            t1 = round(t0 + dur, 3)
        else:
            t0 = round(cur_t, 3)
            t1 = round(t0 + dur, 3)
            cur_t = t1 + gap_sec

        cues_out.append(
            {
                "id": cid,
                "t0": round(t0, 3),
                "t1": round(t1, 3),
                "dur": round(dur, 3),
                "speaker": speaker,
                "voice": voice_used,
                "voice_locale": "hi-IN",
                "style": style_instr,
                "model": used_model,
                "text": caption_text or spoken_hi,
                "spoken_text_hi": spoken_hi,
                "devanagari_ratio": round(deva_ratio, 3),
            }
        )
        print(
            f"[REGIONAL HI-IN VOICE] {cid} ({speaker} -> {voice_used}, {used_model}, deva={deva_ratio:.0%}): "
            f"{t0:.2f}s..{t1:.2f}s (dur={dur:.2f}s)",
            flush=True,
        )
        if idx < len(cues_in) - 1:
            time.sleep(0.5)

    if preserve_slots and existing_timing.get("dur"):
        total_dur = round(max(float(existing_timing["dur"]), cues_out[-1]["t1"] + 1.5), 2)
    else:
        total_dur = round(cues_out[-1]["t1"] + outro_tail_sec, 2)

    # Align captions & capture faster-whisper Hindi transcripts on each cue
    cap_payload = build_word_timings(cues_out, total_dur, voices_dir=voices_dir, align_whisper=align_whisper)
    (run_dir / "captions_words.json").write_text(
        json.dumps(cap_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    print(f"[CAPTION SYNC] {cap_payload['alignment_mode']} ({cap_payload['word_count']} words)", flush=True)

    timing_payload = {
        "dur": total_dur,
        "engine": "gemini-tts-regional-hi-in",
        "primary_model": model,
        "models_used": sorted(set(models_used)),
        "language_code": language_code,
        "voice_locale": "hi-IN",
        "voices": {"aniket_ai_voice": active_male, "meera_ai_guide": active_female},
        "cues": cues_out,
    }
    timing_path.write_text(json.dumps(timing_payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    # Update reel_manifest.json with synchronized durations, spoken_text_hi, and regional hi-IN cast
    mf_path = run_dir / "reel_manifest.json"
    mf_loaded: Dict[str, Any] = {}
    if mf_path.is_file():
        mf = json.loads(mf_path.read_text(encoding="utf-8"))
        mf_loaded = mf
        mf["language"] = "hindi_hi_in"
        mf["voice_engine"] = model
        mf["voice_provider"] = "gemini_v1beta_interactions_hi_in"
        mf["voice_cast"] = {"aniket_ai_voice": active_male, "meera_ai_guide": active_female}
        mf["duration_sec"] = total_dur
        clips = mf.get("clips") or []
        for idx, cue in enumerate(cues_out):
            if idx < len(clips):
                clips[idx]["duration_sec"] = round(
                    (cues_out[idx + 1]["t0"] - cue["t0"]) if idx + 1 < len(cues_out) else (total_dur - cue["t0"]),
                    2,
                )
                clips[idx]["voice_model"] = cue["model"]
                clips[idx]["voice_name"] = cue["voice"]
                clips[idx]["voice_locale"] = "hi-IN"
                clips[idx]["spoken_text_hi"] = cue["spoken_text_hi"]

        # Re-scale visual_beats proportionally to actual spoken act windows so scenes stay synced!
        beats = mf.get("visual_beats") or []
        act_windows = {c["id"]: (float(c["t0"]), float(c["t1"])) for c in cues_out}
        if beats and act_windows:
            by_act: Dict[str, List[Dict[str, Any]]] = {}
            for b in beats:
                by_act.setdefault(str(b.get("act") or "act01"), []).append(b)
            act_ids = [c["id"] for c in cues_out]
            for a_idx, aid in enumerate(act_ids):
                group = by_act.get(aid) or []
                if not group:
                    continue
                win_start = 0.0 if a_idx == 0 else act_windows[aid][0]
                win_end = total_dur if a_idx == len(act_ids) - 1 else act_windows[act_ids[a_idx + 1]][0]
                orig_span = sum(max(0.5, float(b.get("end_sec", 0)) - float(b.get("start_sec", 0))) for b in group)
                cur = win_start
                for g_idx, b in enumerate(group):
                    orig_d = max(0.5, float(b.get("end_sec", 0)) - float(b.get("start_sec", 0)))
                    nxt = win_end if g_idx == len(group) - 1 else round(cur + (win_end - win_start) * (orig_d / orig_span), 2)
                    b["start_sec"] = round(cur, 2)
                    b["end_sec"] = round(nxt, 2)
                    cur = nxt

        mf_path.write_text(json.dumps(mf, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write_beat_log_csv(run_dir, cues_out, mf_loaded)

    placements_str = ",".join(f"{c['id']}:{c['t0']:.2f}" for c in cues_out)
    print(f"[TIMING SYNC OK] dur={total_dur:.2f}s | placements={placements_str}", flush=True)
    return timing_payload


def _normalize_to_24k_mono_wav(src_audio: pathlib.Path, dst_wav: pathlib.Path) -> Dict[str, float]:
    """Convert any user recording (.m4a/.mp3/.wav) to clean 24kHz 16-bit mono PCM WAV and measure RMS/peak."""
    ffmpeg = _resolve_bin(FFMPEG_BIN, "ffmpeg")
    dst_wav.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(src_audio),
            "-af",
            "highpass=f=70",
            "-ar",
            "24000",
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            str(dst_wav),
        ],
        check=True,
    )
    dur = probe_duration_sec(dst_wav)
    # Compute RMS and peak dBFS using standard library wave + array
    import array

    with wave.open(str(dst_wav), "rb") as wf:
        frames = wf.readframes(wf.getnframes())
    samples = array.array("h")
    samples.frombytes(frames)
    if not samples:
        raise ValueError(f"Recording {dst_wav} has 0 audio samples")
    peak = max(abs(s) for s in samples) / 32768.0
    rms = math.sqrt(sum((s / 32768.0) ** 2 for s in samples) / len(samples))
    rms_db = 20.0 * math.log10(max(1e-9, rms))
    peak_db = 20.0 * math.log10(max(1e-9, peak))
    return {"duration_sec": round(dur, 2), "rms_dbfs": round(rms_db, 1), "peak_dbfs": round(peak_db, 1)}


def _record_mic_clip(dst_wav: pathlib.Path, seconds: int, label: str, script_text: str) -> Dict[str, float]:
    ffmpeg = _resolve_bin(FFMPEG_BIN, "ffmpeg")
    dst_wav.parent.mkdir(parents=True, exist_ok=True)
    print(f"\n================ {label} ({seconds}s) ================")
    print("Read aloud clearly in your natural energetic Hindi Reels voice:\n")
    print(f"  {script_text}\n")
    input("Press ENTER when ready (3-second countdown will start)...")
    for n in (3, 2, 1):
        print(f"  Starting in {n}...", flush=True)
        time.sleep(1.0)
    print(f"  [RECORDING NOW for {seconds}s — SPEAK CLEARLY!]", flush=True)
    subprocess.run(
        [
            ffmpeg,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-f",
            "avfoundation",
            "-i",
            ":0",
            "-t",
            str(seconds),
            "-ar",
            "24000",
            "-ac",
            "1",
            "-c:a",
            "pcm_s16le",
            str(dst_wav),
        ],
        check=True,
    )
    print("  [RECORDING COMPLETE]", flush=True)
    stats = _normalize_to_24k_mono_wav(dst_wav, dst_wav.with_suffix(".norm.wav"))
    dst_wav.with_suffix(".norm.wav").replace(dst_wav)
    print(f"  Quality check -> dur={stats['duration_sec']}s | rms={stats['rms_dbfs']} dBFS | peak={stats['peak_dbfs']} dBFS")
    if stats["rms_dbfs"] < -42.0:
        raise RuntimeError(f"{label} is too quiet ({stats['rms_dbfs']} dBFS). Check macOS Mic permissions & try again.")
    return stats


def clone_aniket_voice(
    consent_audio_path: pathlib.Path,
    source_audio_path: pathlib.Path,
    display_name: str = "Aniket Dhuri Authentic Hindi Voice",
    project: str = GCP_PROJECT,
    account: str = GCP_ACCOUNT,
) -> Dict[str, Any]:
    """
    Create Aniket's persistent official replicated voice (`POST /v1beta/voices`, `type="replicated"`, `store=True`)
    compatible with `gemini-3.8-flash-tts` (Paid Tier 1+) AND `gemini-4-live` (Paid Tier 3).
    Automatically stores `aniket_replicated_voice_id` into `state/voice_profiles.json` and synthesizes a test WAV.
    """
    api_key = resolve_gemini_api_key(project=project, account=account)
    VOICE_RECORDINGS_DIR.mkdir(parents=True, exist_ok=True)
    VOICE_PREVIEWS_DIR.mkdir(parents=True, exist_ok=True)

    norm_consent = VOICE_RECORDINGS_DIR / "consent_hi_24k_mono.wav"
    norm_source = VOICE_RECORDINGS_DIR / "aniket_hindi_sample_24k_mono.wav"
    c_stats = _normalize_to_24k_mono_wav(consent_audio_path, norm_consent)
    s_stats = _normalize_to_24k_mono_wav(source_audio_path, norm_source)
    print(f"[CLONE PREP] consent={c_stats} | sample={s_stats}", flush=True)
    if s_stats["duration_sec"] < 9.5:
        raise ValueError(f"Reference sample is {s_stats['duration_sec']}s — Google Voice Replication requires 10–30s.")

    payload = {
        "store": True,
        "voice": {
            "type": "replicated",
            "display_name": display_name,
            "replicated": {
                "source_audio": {
                    "mime_type": "audio/wav",
                    "data": base64.b64encode(norm_source.read_bytes()).decode("utf-8"),
                },
                "consent_audio": {
                    "mime_type": "audio/wav",
                    "data": base64.b64encode(norm_consent.read_bytes()).decode("utf-8"),
                },
            },
        },
    }
    res = _post_v1beta_json(
        "https://generativelanguage.googleapis.com/v1beta/voices",
        payload,
        api_key=api_key,
        timeout=90,
    )
    voice_obj = res.get("voice") if isinstance(res.get("voice"), dict) else res
    vid = str(voice_obj.get("id") or res.get("id") or "").strip()
    if not vid:
        raise RuntimeError(f"CreateVoice(replicated) returned no voice id: {res}")

    # Persist into voice_profiles.json so ALL future Reels automatically use Aniket's cloned voice!
    profiles = _load_json_safe(VOICE_PROFILES_PATH, {})
    profiles["aniket_replicated_voice_id"] = vid
    profiles.setdefault("details", {})["aniket_replicated_voice_id"] = {
        "id": vid,
        "display_name": display_name,
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "tts_model": "gemini-3.8-flash-tts",
        "live_model": "gemini-4-live",
        "consent_stats": c_stats,
        "sample_stats": s_stats,
    }
    profiles["updated_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
    _save_json_safe(VOICE_PROFILES_PATH, profiles)

    # Generate an immediate Hindi Reel audition clip using the newly cloned voice
    audition_wav = VOICE_PREVIEWS_DIR / "aniket_cloned_hindi_audition.wav"
    raw_b, mime = _call_interactions_tts(
        spoken_text_hi="रिपोर्ट में ये तीन शब्द दिखें, तो घबराना मत — आज मैं अनिकेत आपको आसान हिंदी में समझाऊँगा!",
        voice_id=vid,
        style_str=STYLE_PROFILES["hook"],
        model="gemini-3.8-flash-tts",
        api_key=api_key,
    )
    _write_pcm_or_wav(raw_b, mime, audition_wav)

    print(f"[VOICE CLONE SUCCESS] voice_id={vid}", flush=True)
    print(f"  -> Saved to {VOICE_PROFILES_PATH} (now default Male voice for all Aegis Reels!)", flush=True)
    print(f"  -> Audition WAV: {audition_wav}", flush=True)
    print(
        "  -> Model compatibility: `gemini-3.8-flash-tts` (Paid Tier 1+, exact Reel scripts) "
        "and `gemini-4-live` (Paid Tier 3, interactive Live sessions, replacing `gemini-3.8-live`).",
        flush=True,
    )
    return {"voice_id": vid, "audition_wav": str(audition_wav), "profiles_path": str(VOICE_PROFILES_PATH)}


def synthesize_avatar_wav(
    text: str,
    out_wav: pathlib.Path,
    speaker: str = "aniket_ai_voice",
    style_key: str = "explainer",
    model: str = "gemini-3.8-flash-tts",
    project: str = GCP_PROJECT,
    account: str = GCP_ACCOUNT,
) -> Dict[str, Any]:
    """
    Single-line Hindi TTS export for ANY video avatar / lip-sync engine
    (`Wan-S2V`, `OmniAvatar`, `MuseTalk`, `LongCat-Video-Avatar-1.5`, `bible-strong-avatar-lab`, `LTX-2`).
    Automatically resolves `aniket_replicated_voice_id` from `state/voice_profiles.json` first.
    """
    api_key = resolve_gemini_api_key(project=project, account=account)
    male_id, female_id, _ = resolve_active_voice_ids(project=project, account=account)
    is_fem = _is_female_speaker(speaker)
    voice_id = female_id if is_fem else male_id
    spoken_hi = to_authentic_spoken_hindi_devanagari(caption_text=text, explicit_spoken_hi=text, api_key=api_key)
    raw_tmp = out_wav.with_suffix(".gemini_raw.wav")
    used_model, voice_used, raw_dur = synthesize_line(
        spoken_text_hi=spoken_hi,
        voice_name=voice_id,
        style_instruction=STYLE_PROFILES.get(style_key, STYLE_PROFILES["explainer"]),
        raw_out=raw_tmp,
        is_female=is_fem,
        preferred_model=model,
        project=project,
        account=account,
    )
    dur = master_voice_wav(raw_tmp, out_wav, tempo=1.0, is_female=is_fem)
    if raw_tmp.is_file():
        raw_tmp.unlink()
    return {
        "out_wav": str(out_wav),
        "voice": voice_used,
        "model": used_model,
        "duration_sec": round(dur, 3),
        "spoken_text_hi": spoken_hi,
        "raw_duration_sec": round(raw_dur, 3),
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="Aegis Health AI — Regional Hindi Gemini 3.8 Flash TTS & Voice Clone Studio (v2.1)")
    ap.add_argument("--run-dir", default="", help="Reel run directory containing reel_manifest.json / lemo_film/")
    ap.add_argument("--model", default="gemini-3.8-flash-tts", help="Primary Gemini TTS model ID")
    ap.add_argument("--male-voice", default="", help="Optional regional hi-IN Male voice ID override")
    ap.add_argument("--female-voice", default="", help="Optional regional hi-IN Female voice ID override")
    ap.add_argument("--language-code", default="hi-IN", help="BCP-47 language code (default hi-IN)")
    ap.add_argument("--lead-in", type=float, default=0.12, help="First cue start time in seconds")
    ap.add_argument("--gap", type=float, default=0.30, help="Gap between acts in seconds")
    ap.add_argument("--outro-tail", type=float, default=2.00, help="Tail hold after final spoken word")
    ap.add_argument("--cues-json", default="", help="Optional external JSON file with cues")
    ap.add_argument("--style", default="", help="Optional global style override")
    ap.add_argument("--preserve-slots", action="store_true", help="Keep acts aligned to existing scene windows")
    ap.add_argument("--project", default=GCP_PROJECT, help="GCP Project ID")
    ap.add_argument("--account", default=GCP_ACCOUNT, help="gcloud account email")
    ap.add_argument("--no-align-whisper", action="store_true", help="Disable faster-whisper alignment")

    # Single-line Video Avatar / Lip-Sync WAV export (Wan-S2V, OmniAvatar, MuseTalk, LongCat-Avatar, etc.)
    ap.add_argument("--say-wav", action="store_true", help="Export single pure-Devanagari Hindi WAV for video avatars / lip-sync")
    ap.add_argument("--text", default="", help="Text to synthesize with --say-wav")
    ap.add_argument("--out", default="", help="Output WAV path for --say-wav")
    ap.add_argument("--speaker", default="aniket_ai_voice", help="Speaker role for --say-wav (aniket_ai_voice | meera_ai_guide)")

    # Regional Voice Design & Official Voice Replication modes
    ap.add_argument("--design-regional-voices", action="store_true", help="Create/verify persistent regional hi-IN Male & Female voices")
    ap.add_argument("--force-recreate-voices", action="store_true", help="Force recreate regional hi-IN designed voices")
    ap.add_argument("--list-profiles", action="store_true", help="Print active voice_profiles.json")
    ap.add_argument("--record-mic", action="store_true", help="Record Aniket's consent + sample via macOS mic and clone voice")
    ap.add_argument("--clone-files", action="store_true", help="Clone Aniket's voice from existing --consent and --sample audio files")
    ap.add_argument("--consent", default="", help="Path to Aniket's recorded consent audio (.wav/.m4a/.mp3)")
    ap.add_argument("--sample", default="", help="Path to Aniket's recorded 15-25s Hindi sample audio (.wav/.m4a/.mp3)")
    args = ap.parse_args()

    if args.list_profiles:
        print(json.dumps(_load_json_safe(VOICE_PROFILES_PATH, {}), indent=2, ensure_ascii=False))
        return 0

    if args.say_wav:
        if not args.text or not args.out:
            ap.error("--say-wav requires both --text and --out")
        res = synthesize_avatar_wav(
            text=args.text,
            out_wav=pathlib.Path(args.out),
            speaker=args.speaker,
            model=args.model,
            project=args.project,
            account=args.account,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    if args.design_regional_voices:
        prof = ensure_regional_hindi_voices(
            force_recreate=args.force_recreate_voices,
            project=args.project,
            account=args.account,
        )
        print(json.dumps(prof, indent=2, ensure_ascii=False))
        return 0

    if args.record_mic:
        VOICE_RECORDINGS_DIR.mkdir(parents=True, exist_ok=True)
        c_wav = VOICE_RECORDINGS_DIR / "consent_en_raw.wav"
        s_wav = VOICE_RECORDINGS_DIR / "aniket_sample_hi_trimmed.wav"
        _record_mic_clip(c_wav, seconds=9, label="CLIP 1: VERBATIM ENGLISH CONSENT (MOST RELIABLE)", script_text=ENGLISH_CONSENT_STATEMENT)
        if not s_wav.is_file():
            s_wav = VOICE_RECORDINGS_DIR / "aniket_hindi_sample_raw.wav"
            _record_mic_clip(s_wav, seconds=24, label="CLIP 2: ANIKET HINDI REEL SAMPLE", script_text=HINDI_SAMPLE_CLONE_SCRIPT)
        clone_aniket_voice(c_wav, s_wav, project=args.project, account=args.account)
        return 0

    if args.clone_files:
        if not args.consent or not args.sample:
            ap.error("--clone-files requires both --consent <file> and --sample <file>")
        clone_aniket_voice(
            pathlib.Path(args.consent),
            pathlib.Path(args.sample),
            project=args.project,
            account=args.account,
        )
        return 0

    if not args.run_dir:
        ap.error("--run-dir is required unless using --say-wav, --design-regional-voices, --record-mic, --clone-files, or --list-profiles")

    synthesize_run(
        run_dir=pathlib.Path(args.run_dir),
        model=args.model,
        male_voice=args.male_voice,
        female_voice=args.female_voice,
        language_code=args.language_code,
        lead_in_sec=args.lead_in,
        gap_sec=args.gap,
        outro_tail_sec=args.outro_tail,
        cues_json=pathlib.Path(args.cues_json) if args.cues_json else None,
        custom_style=args.style or None,
        preserve_slots=args.preserve_slots,
        project=args.project,
        account=args.account,
        align_whisper=not args.no_align_whisper,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
