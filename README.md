<div align="center">

# AdPulse

**Audit static ad creatives with Gemini Vision and a 10-point scoring rubric.**

![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-3776ab?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.136-009688?style=flat-square&logo=fastapi&logoColor=white)
![Gemini](https://img.shields.io/badge/Gemini-3.5%20Flash%20Lite-4285F4?style=flat-square&logo=googlegemini&logoColor=white)
![GSAP](https://img.shields.io/badge/Motion-GSAP%203-88CE02?style=flat-square&logo=greensock&logoColor=white)

<br/>

<img src="docs/dashboard.png" alt="AdPulse studio dashboard showing KPI summary, score comparison bars, and four scored ad cards" width="960"/>

</div>

---

## Why AdPulse Exists

Ad creative reviews usually turn into vague opinions about color or font choices. AdPulse runs a two-pass check instead: it extracts structured elements from each image (hook, CTA, offer type, visual hierarchy, copy tone, and audience), then scores the whole batch against one fixed 10-point rubric.

You can browse the included OnePlus sample set offline from `cache.json` or drop in 2 to 15 of your own PNG, JPG, or WEBP ads for a live audit.

---

## Sample Creatives Audited

These four creatives ship in [`public/ads/`](public/ads/) and power the offline sample view:

<table>
  <tr>
    <td align="center" width="25%">
      <img src="public/ads/ad_1.jpg" alt="OnePlus Pad creative ad_1" width="210"/><br/>
      <strong><code>ad_1.jpg</code> — 8.0 / 10</strong><br/>
      <sub><code>product-focus</code> · <code>direct-response</code></sub><br/>
      <sub>Clear product framing and offer price; low emotional pull.</sub>
    </td>
    <td align="center" width="25%">
      <img src="public/ads/ad_2.jpg" alt="OnePlus Pad slim profile ad_2" width="210"/><br/>
      <strong><code>ad_2.jpg</code> — 8.0 / 10</strong><br/>
      <sub><code>product-focus</code> · <code>direct-response</code></sub><br/>
      <sub>Strong thinness hook (5.94 mm) with clean focal hierarchy.</sub>
    </td>
    <td align="center" width="25%">
      <img src="public/ads/ad_3.jpg" alt="OnePlus Buds EMI offer ad_3" width="210"/><br/>
      <strong><code>ad_3.jpg</code> — 9.0 / 10 (Standout)</strong><br/>
      <sub><code>product-focus</code> · <code>direct-response</code></sub><br/>
      <sub>Leads with a ₹19 + EMI price anchor and direct Buy Now CTA.</sub>
    </td>
    <td align="center" width="25%">
      <img src="public/ads/ad_4.jpg" alt="OnePlus Nord CE6 Lite ad_4" width="210"/><br/>
      <strong><code>ad_4.jpg</code> — 8.5 / 10 (Standout)</strong><br/>
      <sub><code>product-focus</code> · <code>direct-response</code></sub><br/>
      <sub>Pairs time-bound urgency with a dual-finish hardware shot.</sub>
    </td>
  </tr>
</table>

---

## Studio Views

| Creative Lightbox Inspector | Batch Upload Workspace |
| :---: | :---: |
| <img src="docs/inspector.png" alt="AdPulse lightbox inspecting ad_3.jpg next to its signal table" width="460"/> | <img src="docs/upload.png" alt="AdPulse drag-and-drop creative batch uploader" width="460"/> |
| Click any card image to inspect the creative full-size beside its hook, CTA, palette, offer, and target audience. | Queue 2 to 15 images (PNG, JPG, or WEBP up to 10 MB each). Duplicate filenames receive unique sequential IDs automatically. |

---

## How the Pipeline Works

```mermaid
flowchart LR
    A["Ad Images (2-15)"] --> B["Pillow RGB/JPEG Resize (<=1024 px)"]
    B --> C["Gemini Vision: Extract Creative Signals"]
    C --> D["Gemini: Score Batch on 10-Point Rubric"]
    D --> E["Standouts, Patterns & Next Test Concepts"]
```

### 10-Point Scoring Rubric

| Factor | Weight | What Moves the Score |
| :--- | :---: | :--- |
| **Hook clarity** | 0 – 3.0 | 0 for vague copy; 3.0 for an immediate, specific focal hook |
| **CTA strength** | 0 – 2.5 | 0 if missing; 2.5 for a clear action prompt |
| **Visual hierarchy** | 0 – 2.0 | 0 if crowded; 2.0 when the eye lands on subject, hook, and CTA in order |
| **Offer urgency** | 0 – 1.5 | 0.5 with no offer; 1.5 for explicit pricing, EMI, or time limits |
| **Emotional resonance** | 0 – 1.0 | 0 if flat; 1.0 when the framing triggers a clear buyer emotion |

---

## Quick Start

### Windows (One-Click)

Double-click [`run.bat`](run.bat) in the project folder. It starts Uvicorn on `http://127.0.0.1:8000` (using `.venv\Scripts\python.exe` if present) and opens your browser.

### Manual Setup (Windows, macOS, Linux)

1. **Create a virtual environment and install dependencies:**

   ```bash
   python -m venv .venv

   # Windows
   .venv\Scripts\activate

   # macOS / Linux
   source .venv/bin/activate

   pip install -r requirements.txt
   ```

2. **Configure your Gemini API key** (skip this step if you only want to view the pre-cached sample set):

   ```bash
   # .env
   GEMINI_API_KEY=your_gemini_api_key_here
   ```

   `GOOGLE_API_KEY` is also accepted if you already export it in your shell.

3. **Run the server:**

   ```bash
   python -m uvicorn api.index:app --reload --host 127.0.0.1 --port 8000
   ```

   Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

---

## API Reference

| Method & Path | Purpose |
| :--- | :--- |
| `GET /` | Serves the single-page studio ([`public/index.html`](public/index.html)) |
| `GET /health` | Liveness check (`{"status": "ok", "app": "AdPulse"}`) |
| `GET /api/status` | Reports disk image count, cached breakdown count, and `gemini_key_set` |
| `GET /api/sample` | Returns the pre-built sample audit (`{breakdowns, report}`) from `cache.json` |
| `POST /api/audit-uploads` | Accepts multipart `files` (2–15 PNG/JPG/WEBP images, max 10 MB each) and runs live scoring |

To rebuild [`cache.json`](cache.json) from the images in [`public/ads/`](public/ads/):

```bash
python -c "from engine.auditor import audit_disk_creatives; audit_disk_creatives(force_refresh=True)"
```

---

## Project Layout

```text
AdPulse/
├── api/
│   ├── __init__.py
│   └── index.py          # FastAPI routes and upload validation
├── docs/
│   ├── dashboard.png     # Full studio dashboard capture
│   ├── inspector.png     # Lightbox signal view capture
│   └── upload.png        # Batch upload workspace capture
├── engine/
│   ├── __init__.py
│   ├── auditor.py        # Pillow encoding, cache I/O, and Gemini calls
│   └── rubric.py         # Pydantic response schemas and scoring prompts
├── public/
│   ├── ads/              # Sample OnePlus creative images
│   └── index.html        # Single-page UI with GSAP 3 + WAAPI fallback
├── tests/
│   └── test_smoke.py     # Route, cache, and duplicate-filename tests
├── cache.json            # Pre-built OnePlus sample audit
├── requirements.txt      # Python dependencies
└── run.bat               # Windows local launcher
```

## Tests

```bash
python -m unittest discover -s tests -v
```
