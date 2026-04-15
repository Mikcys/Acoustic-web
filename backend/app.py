from pathlib import Path

import numpy as np
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.audio_core import AcousticProcessor


class ProcessRequest(BaseModel):
    # Interleaved [L, R, L, R, ...] normalized audio samples.
    samples: list[float] = Field(default_factory=list)
    channels: int = 2


class ToleranceRequest(BaseModel):
    tolerance: int = Field(ge=1, le=10)


app = FastAPI(title="Acoustic Wall Web API", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

processor = AcousticProcessor(tolerance=2, buffer_size=12)
ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = ROOT / "frontend"


@app.get("/api/health")
def health() -> dict:
    return {"ok": True}


@app.get("/api/state")
def state() -> dict:
    return {"tolerance": processor.tolerance, "buffer_size": processor.buffer_size}


@app.post("/api/tolerance")
def update_tolerance(payload: ToleranceRequest) -> dict:
    processor.set_tolerance(payload.tolerance)
    return {"ok": True, "tolerance": processor.tolerance}


@app.post("/api/process")
def process_audio(payload: ProcessRequest) -> dict:
    if payload.channels != 2:
        return {"error": "This demo expects stereo audio (2 channels)."}
    if not payload.samples:
        return {
            "status": "MUTED (Conf: 0%)",
            "active": False,
            "delay": 0,
            "volume": 0.0,
            "confidence": 0.0,
            "tolerance": processor.tolerance,
        }
    if len(payload.samples) % payload.channels != 0:
        return {"error": "Invalid sample length for given channels."}

    array_data = np.array(payload.samples, dtype=np.float32).reshape(-1, payload.channels)
    return processor.process_frame(array_data)


if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(FRONTEND_DIR)), name="static")


@app.get("/")
def index() -> FileResponse:
    index_file = FRONTEND_DIR / "index.html"
    return FileResponse(index_file)
