import sys
from pathlib import Path
from typing import List

# Ensure engine/ resolves regardless of launch cwd.
sys.path.insert(0, str(Path(__file__).parent.parent))

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from engine.auditor import (
    CREATIVES_DIR,
    IMAGE_EXTENSIONS,
    _get_gemini_key,
    _read_cache,
    audit_uploaded_creatives,
    load_cached_audit,
)

ALLOWED_MIME_TYPES = {"image/png", "image/jpeg", "image/jpg", "image/webp"}
MAX_IMAGE_BYTES = 10 * 1024 * 1024
MIN_UPLOADS = 2
MAX_UPLOADS = 15

app = FastAPI(title="AdPulse", description="Visual ad creative audit & scoring studio")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

PUBLIC_DIR = Path(__file__).parent.parent / "public"

if (PUBLIC_DIR / "ads").exists():
    app.mount("/ads", StaticFiles(directory=str(PUBLIC_DIR / "ads")), name="ads")


@app.head("/")
@app.get("/")
async def index_page():
    """Serve the AdPulse single-page studio."""
    html_file = PUBLIC_DIR / "index.html"
    if not html_file.exists():
        raise HTTPException(status_code=404, detail="public/index.html not found.")
    return FileResponse(str(html_file))


@app.head("/health")
@app.get("/health")
async def health_check():
    """Lightweight liveness check."""
    return {"status": "ok", "app": "AdPulse"}


@app.get("/api/status")
async def workspace_status():
    """Report sample creative count, cache readiness, and Gemini key presence."""
    cache = _read_cache()
    disk_images = [p for ext in IMAGE_EXTENSIONS for p in CREATIVES_DIR.glob(ext)]
    cached_items = len([k for k in cache if k != "__report__"])
    return {
        "app": "AdPulse",
        "ads_on_disk": len(disk_images),
        "cached_breakdowns": cached_items,
        "has_report": "__report__" in cache,
        "ready": cached_items > 0,
        "gemini_key_set": bool(_get_gemini_key()),
    }


@app.get("/api/sample")
async def sample_audit():
    """Return the pre-computed sample brand audit from cache.json."""
    cache = _read_cache()
    if not cache:
        raise HTTPException(
            status_code=404,
            detail="cache.json is missing or empty. Run audit_disk_creatives() locally first.",
        )
    return load_cached_audit()


@app.post("/api/audit-uploads")
async def audit_uploads(files: List[UploadFile] = File(...)):
    """Validate 2-15 uploaded creative images and run live vision scoring."""
    if not files:
        raise HTTPException(status_code=400, detail="No files uploaded.")
    if len(files) < MIN_UPLOADS:
        raise HTTPException(status_code=400, detail=f"Upload at least {MIN_UPLOADS} images.")
    if len(files) > MAX_UPLOADS:
        raise HTTPException(status_code=400, detail=f"Maximum {MAX_UPLOADS} images per batch.")

    payloads: list[tuple[str, bytes]] = []
    for upload in files:
        if upload.content_type not in ALLOWED_MIME_TYPES:
            raise HTTPException(
                status_code=400,
                detail=f"'{upload.filename}' is unsupported (PNG, JPG, or WEBP only).",
            )
        raw = await upload.read()
        if len(raw) > MAX_IMAGE_BYTES:
            raise HTTPException(
                status_code=400,
                detail=f"'{upload.filename}' exceeds the 10 MB limit.",
            )
        payloads.append((upload.filename, raw))

    try:
        return audit_uploaded_creatives(payloads)
    except EnvironmentError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Audit failed: {exc}") from exc
