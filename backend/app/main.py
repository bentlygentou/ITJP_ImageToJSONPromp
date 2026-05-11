"""FastAPI entry — exposes the OMNIVISION pipeline + Module 13 dashboard data."""
from __future__ import annotations
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import orchestrator, db

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"
DATA = ROOT / "data"
INPUTS = DATA / "inputs"
OUTPUTS = DATA / "outputs"
for d in (INPUTS, OUTPUTS):
    d.mkdir(parents=True, exist_ok=True)

db.init_db()

app = FastAPI(
    title="OMNIVISION",
    version="1.0",
    description="Autonomous Visual Intelligence + Multi-Agent Orchestration Platform",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], allow_credentials=False,
    allow_methods=["*"], allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"status": "ok", "modules": list(range(1, 15))}


@app.post("/api/analyze")
async def analyze(
    file: UploadFile = File(...),
    category: str = Form("unknown"),
):
    """Run the full Module 1→11 pipeline on an uploaded image."""
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image.")
    data = await file.read()
    if len(data) < 1024:
        raise HTTPException(status_code=400, detail="Image too small (<1KB).")
    if len(data) > 20 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Image too large (>20MB).")

    result = orchestrator.run(data, filename=file.filename, category=category)

    # Persist raw input + JSON output for inspection
    saved = INPUTS / f"{result.job_id}__{file.filename}"
    saved.write_bytes(data)
    out_path = OUTPUTS / f"{result.job_id}.json"
    out_path.write_text(result.model_dump_json(indent=2), encoding="utf-8")

    return JSONResponse(result.model_dump())


@app.get("/api/images")
def images(limit: int = 50):
    return db.list_images(limit=limit)


@app.get("/api/images/{image_id}")
def image_detail(image_id: str):
    out = db.get_image(image_id)
    if not out:
        raise HTTPException(status_code=404, detail="not found")
    return out


@app.get("/api/stats")
def stats():
    """Module 13 — dashboard overview."""
    return db.stats_summary()


@app.get("/api/inputs/{image_id}")
def raw_input(image_id: str):
    matches = list(INPUTS.glob(f"{image_id}__*"))
    if not matches:
        raise HTTPException(status_code=404, detail="raw input not found")
    return FileResponse(matches[0])


# Serve the single-page frontend at root.
if FRONTEND.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND), html=True), name="frontend")
