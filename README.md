# AdPulse

Visual ad creative audit and 10-point scoring studio built with FastAPI, Google Gemini (`gemini-3.5-flash-lite`), and a motion-choreographed HTML5 workspace.

## What It Does

Upload 2 to 15 ad images (PNG, JPG, or WEBP) or inspect the pre-cached OnePlus sample set. AdPulse extracts structured creative signals for each ad and scores the batch on a 10-point rubric:

- **Hook clarity** (0–3.0 pts)
- **CTA strength** (0–2.5 pts)
- **Visual hierarchy** (0–2.0 pts)
- **Offer urgency** (0–1.5 pts)
- **Emotional resonance** (0–1.0 pt)

The report flags standout creatives, summarizes winning patterns across the batch, and lists 3 to 5 follow-up test concepts.

## Structure

```text
AdPulse/
├── api/
│   ├── __init__.py
│   └── index.py          # FastAPI app and HTTP endpoints
├── engine/
│   ├── __init__.py
│   ├── auditor.py        # Image encoding, caching, and Gemini calls
│   └── rubric.py         # Signal extraction and scoring prompts
├── public/
│   ├── index.html        # Single-page UI with GSAP/WAAPI motion
│   └── ads/              # Sample creative images
├── tests/
│   └── test_smoke.py     # API validation and cache smoke tests
├── cache.json            # Pre-built sample audit
└── requirements.txt
```

## Local Setup

1. Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # macOS/Linux:
   source .venv/bin/activate
   ```

2. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

3. Set `GEMINI_API_KEY` in your environment or `.env` (only needed for live uploads; the sample audit works offline from `cache.json`):

   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   ```

4. Start the server:

   ```bash
   python -m uvicorn api.index:app --reload --host 0.0.0.0 --port 8000
   ```

   Open `http://localhost:8000`.

## API Endpoints

- `GET /` — Serves `public/index.html`
- `GET /health` — Returns `{"status": "ok", "app": "AdPulse"}`
- `GET /api/status` — Disk image count, cache readiness, and `GEMINI_API_KEY` status
- `GET /api/sample` — Returns the cached sample audit (`{breakdowns, report}`)
- `POST /api/audit-uploads` — Multipart upload (`files`) of 2–15 images (max 10 MB each)

## Rebuild the Sample Cache

Place PNG/JPG/WEBP images in `public/ads/` and run:

```bash
python -c "from engine.auditor import audit_disk_creatives; audit_disk_creatives(force_refresh=True)"
```
