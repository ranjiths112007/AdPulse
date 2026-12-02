import base64
import io
import json
import logging
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from PIL import Image

from engine.rubric import CREATIVE_SIGNAL_PROMPT, PORTFOLIO_SCORING_PROMPT

logger = logging.getLogger(__name__)

load_dotenv()

ROOT_DIR = Path(__file__).parent.parent
CREATIVES_DIR = ROOT_DIR / "public" / "ads"
CACHE_FILE = ROOT_DIR / "cache.json"
VISION_MODEL = "meta-llama/llama-4-scout-17b-16e-instruct"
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


def _encode_rgb_jpeg(img: Image.Image, max_px: int = 1024) -> str:
    rgb = img.convert("RGB")
    rgb.thumbnail((max_px, max_px), Image.LANCZOS)
    buf = io.BytesIO()
    rgb.save(buf, format="JPEG", quality=82)
    return base64.b64encode(buf.getvalue()).decode()


def _create_groq_client():
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise EnvironmentError(
            "GROQ_API_KEY is missing. Set it in your environment or .env file."
        )
    try:
        from groq import Groq
    except ImportError as exc:
        raise EnvironmentError(
            "The 'groq' package is not installed. Run: pip install -r requirements.txt"
        ) from exc
    return Groq(api_key=api_key)


def _extract_creative_signals(client, b64_jpeg: str) -> dict:
    res = client.chat.completions.create(
        model=VISION_MODEL,
        response_format={"type": "json_object"},
        max_tokens=800,
        messages=[
            {"role": "system", "content": CREATIVE_SIGNAL_PROMPT},
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/jpeg;base64,{b64_jpeg}"},
                    },
                    {"type": "text", "text": "Inspect this ad creative and return JSON only."},
                ],
            },
        ],
    )
    return json.loads(res.choices[0].message.content)


def _score_portfolio(client, signals: list[dict]) -> dict:
    trimmed = [
        {k: v for k, v in item.items() if k not in ("image_b64", "image_path")}
        for item in signals
    ]
    res = client.chat.completions.create(
        model=VISION_MODEL,
        response_format={"type": "json_object"},
        max_tokens=2000,
        messages=[
            {"role": "system", "content": PORTFOLIO_SCORING_PROMPT},
            {
                "role": "user",
                "content": f"Creative signals for this brand:\n\n{json.dumps(trimmed, indent=2, ensure_ascii=False)}",
            },
        ],
    )
    return json.loads(res.choices[0].message.content)


def load_sample_creatives() -> list[dict]:
    """Load and encode creatives from public/ads/."""
    items = []
    for pattern in IMAGE_EXTENSIONS:
        for path in sorted(CREATIVES_DIR.glob(pattern)):
            with Image.open(path) as img:
                b64 = _encode_rgb_jpeg(img)
            items.append({
                "id": path.stem,
                "filename": path.name,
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
    client = _create_groq_client()
    creatives = load_sample_creatives()
    cache = {} if force_refresh else _read_cache()

    signals = []
    for idx, item in enumerate(creatives):
        if item["id"] in cache:
            logger.info("[%d/%d] Cache hit: %s", idx + 1, len(creatives), item["id"])
            signals.append(cache[item["id"]])
            continue

        logger.info("[%d/%d] Auditing: %s", idx + 1, len(creatives), item["id"])
        sig = _extract_creative_signals(client, item["image_b64"])
        sig["ad_id"] = item["id"]
        sig["filename"] = item["filename"]
        sig["image_path"] = item["image_path"]
        cache[item["id"]] = sig
        _write_cache(cache)
        signals.append(sig)
        if idx < len(creatives) - 1:
            time.sleep(2)  # Stay within Groq vision rate limits.

    report = _score_portfolio(client, signals)
    cache["__report__"] = report
    _write_cache(cache)
    return {"breakdowns": signals, "report": report}


def audit_uploaded_creatives(image_files: list[tuple[str, bytes]]) -> dict:
    """Audit uploaded creative bytes in memory without touching disk."""
    client = _create_groq_client()
    signals = []

    for idx, (filename, raw) in enumerate(image_files):
        logger.info("[%d/%d] Auditing upload: %s", idx + 1, len(image_files), filename)
        with Image.open(io.BytesIO(raw)) as img:
            b64 = _encode_rgb_jpeg(img)

        sig = _extract_creative_signals(client, b64)
        sig["ad_id"] = Path(filename).stem
        sig["filename"] = filename
        sig["image_b64"] = b64
        sig["image_path"] = None
        signals.append(sig)

        if idx < len(image_files) - 1:
            time.sleep(2)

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
