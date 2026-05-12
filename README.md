# Synapx — Autonomous FNOL Claims Agent

A small full-stack demo that ingests First Notice of Loss (FNOL) documents as **PDF or UTF-8 TXT**, extracts structured fields with **Google Gemini**, flags missing mandatory values, and recommends a **routing bucket** (fast-track, manual review, investigation, or specialist) using deterministic rules.

---

## Approach

### Architecture

- **Backend — FastAPI** exposes `POST /api/process`, which accepts a multipart file upload, branches on `.pdf` vs `.txt`, and returns JSON aligned with the assignment schema (`extractedFields`, `missingFields`, `recommendedRoute`, `reasoning`).
- **LLM — Gemini (`google-genai`)** performs a single extraction pass. PDFs are sent as inline document bytes; text files are sent as narrative. Responses use a **JSON schema** so field names and types stay stable.
- **Routing** does not rely on the model for the final queue: the API computes **missing mandatory fields** (empty strings or missing numeric estimates), then applies **priority rules**—manual review if anything required is absent; otherwise investigation keywords in the description; otherwise injury-type claims; otherwise fast-track when estimated damage is under **$25,000**; otherwise manual review for high or unclear severity.
- **Frontend — React (Vite)** uploads the file, shows **recommended route** and **reasoning**, lists **missing fields** grouped by category, and displays **extracted fields** under the same five groups as the brief (policy, incident, parties, asset, other mandatory). Dev requests to `/api` are **proxied** to the backend on port **8000**.

### Repository layout

| Path | Role |
|------|------|
| `backend/` | FastAPI app (`app/main.py`), Gemini client (`app/gemini_service.py`), routing (`app/routing.py`), settings (`app/config.py`) |
| `frontend/` | Vite + React UI |
| `loss_notice.pdf` | Sample FNOL-style PDF |
| `sample_fnol_*.txt` | Sample TXT narratives for testing |

---

## Prerequisites

- **Python 3.11+** (virtual environment recommended under `backend/venv`)
- **Node.js** LTS (for the frontend)
- A **Gemini API key** from [Google AI Studio](https://aistudio.google.com/apikey)

---

## Configuration

1. Copy `backend/.env.example` to `backend/.env`.
2. Set your key:

```env
GEMINI_API_KEY=your_key_here
```

Optional:

```env
GEMINI_MODEL=gemini-2.5-flash
```

The SDK also recognizes `GOOGLE_API_KEY` if you prefer that name.

---

## Steps to run

### 1. Backend

```powershell
cd backend
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- Health check: [http://127.0.0.1:8000/api/health](http://127.0.0.1:8000/api/health)
- Interactive docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

### 2. Frontend

In a **second** terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open the URL Vite prints (usually [http://localhost:5173](http://localhost:5173)). Upload a `.pdf` or `.txt` FNOL; the UI calls `/api/process` via the dev proxy.

### 3. Production build (optional)

```powershell
cd frontend
npm run build
npm run preview
```

If you change the backend port, update `frontend/vite.config.js` (`server.proxy['/api'].target`) to match.

---

## Sample inputs

- `loss_notice.pdf` — Form-style demo PDF.
- `sample_fnol_vehicle_complete.txt` — Narrative with most fields populated (good for end-to-end extraction).
- `sample_fnol_partial_missing.txt` — Incomplete draft (good for **missing fields** / manual review behavior).

---

## Troubleshooting

- **`WinError 10013` or “address already in use” on port 8000:** Another process (often a previous `uvicorn`) is bound to that port. Stop it or run uvicorn on another port (and update the Vite proxy if you use the UI).
- **`GEMINI_API_KEY` errors:** Ensure `backend/.env` exists and is loaded from the `backend` working directory when you start uvicorn.
