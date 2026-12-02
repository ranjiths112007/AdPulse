import base64
import io
import json
import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from PIL import Image

from engine.rubric import (
    CREATIVE_SIGNAL_PROMPT,
    PORTFOLIO_SCORING_PROMPT,
    CreativeSignalsSchema,
    PortfolioReportSchema,
)

logger = logging.getLogger(__name__)

load_dotenv()

ROOT_DIR = Path(__file__).parent.parent
CREATIVES_DIR = ROOT_DIR / "public" / "ads"
CACHE_FILE = ROOT_DIR / "cache.json"
VISION_MODEL = "gemini-3.5-flash-lite"
IMAGE_EXTENSIONS = ("*.png", "*.jpg", "*.jpeg", "*.webp")


def _read_cache() -> dict:
    if not CACHE_FILE.exists():
        return {}
    try:
        return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _write_cache(payload: dict) -> None:
    CACHE_FILE.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def _encode_rgb_jpeg(img: Image.Image, max_px: int = 1024) -> tuple[bytes, str]:
    rgb = img.convert("RGB")
    rgb.thumbnail((max_px, max_px), Image.LANCZOS)
    buf = io.BytesIO()
    rgb.save(buf, format="JPEG", quality=82)
    raw = buf.getvalue()
    return raw, base64.b64encode(raw).decode()


def _get_gemini_key() -> str | None:
    return os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")


def _create_gemini_client():
    api_key = _get_gemini_key()
    if not api_key:
        raise EnvironmentError(
            "GEMINI_API_KEY is missing. Set it in your environment or .env file."
        )
    try:
        from google import genai
    except ImportError as exc:
        raise EnvironmentError(
            "The 'google-genai' package is not installed. Run: pip install -r requirements.txt"
        ) from exc
    return genai.Client(api_key=api_key)


def _extract_creative_signals(client, jpeg_bytes: bytes) -> dict:
    from google.genai import types

    res = client.models.generate_content(
        model=VISION_MODEL,
        contents=[
            types.Part.from_bytes(data=jpeg_bytes, mime_type="image/jpeg"),
            "Inspect this ad creative and return JSON only.",
        ],
        config=types.GenerateContentConfig(
            system_instruction=CREATIVE_SIGNAL_PROMPT,
            response_mime_type="application/json",
            response_schema=CreativeSignalsSchema,
            max_output_tokens=4096,
        ),
    )
    return json.loads(res.text)


def _score_portfolio(client, signals: list[dict]) -> dict:
    from google.genai import types

    trimmed = [
        {k: v for k, v in item.items() if k not in ("image_b64", "image_path")}
        for item in signals
    ]
    res = client.models.generate_content(
        model=VISION_MODEL,
        contents=f"Creative signals for this brand:\n\n{json.dumps(trimmed, indent=2, ensure_ascii=False)}",
        config=types.GenerateContentConfig(
            system_instruction=PORTFOLIO_SCORING_PROMPT,
            response_mime_type="application/json",
            response_schema=PortfolioReportSchema,
            max_output_tokens=8192,
        ),
    )
    report = json.loads(res.text)
    expected_ids = [s["ad_id"] for s in signals]
    scored = report.get("scored_ads") or []
    if len(scored) == len(expected_ids) and any(s.get("ad_id") not in expected_ids for s in scored):
        remap = {s.get("ad_id"): exp for s, exp in zip(scored, expected_ids)}
        for s, exp in zip(scored, expected_ids):
            s["ad_id"] = exp
        for key in ("top_performers", "bottom_performers"):
            report[key] = [remap.get(x, x) for x in report.get(key, [])]
    return report


def load_sample_creatives() -> list[dict]:
    """Load and encode creatives from public/ads/."""
    items = []
    for pattern in IMAGE_EXTENSIONS:
        for path in sorted(CREATIVES_DIR.glob(pattern)):
            with Image.open(path) as img:
                jpeg_bytes, b64 = _encode_rgb_jpeg(img)
            items.append({
                "id": path.stem,
                "filename": path.name,
                "jpeg_bytes": jpeg_bytes,
                "image_b64": b64,
                "image_path": f"/ads/{path.name}",
            })
    if not items:
        raise FileNotFoundError(
            f"No creative images found in {CREATIVES_DIR}."
        )
    return items


def audit_disk_creatives(force_refresh: bool = False) -> dict:
    """Audit creatives in public/ads/ and persist results to cache.json."""
    client = _create_gemini_client()
    creatives = load_sample_creatives()
    cache = {} if force_refresh else _read_cache()

    signals = []
    for idx, item in enumerate(creatives):
        if item["id"] in cache:
            logger.info("[%d/%d] Cache hit: %s", idx + 1, len(creatives), item["id"])
            signals.append(cache[item["id"]])
            continue

        logger.info("[%d/%d] Auditing: %s", idx + 1, len(creatives), item["id"])
        sig = _extract_creative_signals(client, item["jpeg_bytes"])
        sig["ad_id"] = item["id"]
        sig["filename"] = item["filename"]
        sig["image_path"] = item["image_path"]
        cache[item["id"]] = sig
        _write_cache(cache)
        signals.append(sig)

    report = _score_portfolio(client, signals)
    cache["__report__"] = report
    _write_cache(cache)
    return {"breakdowns": signals, "report": report}


def audit_uploaded_creatives(image_files: list[tuple[str, bytes]]) -> dict:
    """Audit uploaded creative bytes in memory without touching disk."""
    client = _create_gemini_client()
    signals = []

    for idx, (filename, raw) in enumerate(image_files):
        logger.info("[%d/%d] Auditing upload: %s", idx + 1, len(image_files), filename)
        with Image.open(io.BytesIO(raw)) as img:
            jpeg_bytes, b64 = _encode_rgb_jpeg(img)

        sig = _extract_creative_signals(client, jpeg_bytes)
        sig["ad_id"] = f"ad_{idx + 1}"
        sig["filename"] = filename
        sig["image_b64"] = b64
        sig["image_path"] = None
        signals.append(sig)

    report = _score_portfolio(client, signals)
    return {"breakdowns": signals, "report": report}


def load_cached_audit() -> dict:
    """Return pre-computed sample audit from cache.json."""
    cache = _read_cache()
    report = cache.get("__report__", {
        "scored_ads": [],
        "top_performers": [],
        "bottom_performers": [],
        "pattern_analysis": "Sample cache has breakdowns without a summary report. Rebuild cache.json locally.",
        "creative_ideas": [],
    })
    breakdowns = [v for k, v in cache.items() if k != "__report__"]
    return {"breakdowns": breakdowns, "report": report}
