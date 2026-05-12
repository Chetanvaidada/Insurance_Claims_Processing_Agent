from __future__ import annotations

from google.genai.errors import APIError

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from app.gemini_service import extract_fnol_from_document, extract_fnol_from_plain_text
from app.routing import compute_missing_fields, decide_route
from app.schemas import ClaimProcessResponse

ALLOWED_EXTENSIONS = {".pdf", ".txt"}

app = FastAPI(title="FNOL Claims Agent", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
        "http://127.0.0.1:4173",
        "http://localhost:4173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/api/process", response_model=ClaimProcessResponse)
async def process_claim(file: UploadFile = File(...)) -> ClaimProcessResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required.")

    suffix = ""
    if "." in file.filename:
        suffix = file.filename.rsplit(".", 1)[-1].lower()
        suffix = f".{suffix}"

    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{suffix or file.filename}'. Upload a PDF or TXT file.",
        )

    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")

    try:
        if suffix == ".pdf":
            extracted = extract_fnol_from_document(
                mime_type="application/pdf",
                data=raw,
                filename=file.filename,
            )
        else:
            text = raw.decode("utf-8")
            extracted = extract_fnol_from_plain_text(text=text, filename=file.filename)
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="TXT files must be UTF-8 encoded.") from exc
    except APIError as exc:
        raise HTTPException(status_code=502, detail=f"Gemini API error: {exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to process document: {exc}") from exc

    missing = compute_missing_fields(extracted)
    route, reasoning = decide_route(extracted)

    return ClaimProcessResponse(
        extractedFields=extracted,
        missingFields=missing,
        recommendedRoute=route,
        reasoning=reasoning,
    )
