# Acoustic Wall (Web + Desktop)

This project now includes:

- your original desktop app at `main.py/myacousticproject.py`
- a web version with a Python API backend and browser frontend

## Run the website locally

1. Create and activate a virtual environment (optional but recommended):
  - PowerShell:
    - `python -m venv .venv`
    - `.venv\Scripts\Activate.ps1`
2. Install dependencies:
  - `pip install -r requirements.txt`
3. Start the web app:
  - `uvicorn backend.app:app --reload`
4. Open:
  - [http://127.0.0.1:8000](http://127.0.0.1:8000)

## Web app structure

- `backend/audio_core.py`
  - extracted audio decision logic (`delay`, `confidence`, `ACTIVE/MUTED`)
- `backend/app.py`
  - FastAPI server with:
    - `POST /api/process` for audio frame processing
    - `POST /api/tolerance` to update sensitivity
    - `GET /api/state` and `GET /api/health`
- `frontend/index.html` + `frontend/app.js`
  - browser UI for status, delay meter, tolerance slider, and mic input

## Notes

- Browser microphones are usually mono. The frontend duplicates mono to pseudo-stereo for compatibility with your current algorithm.
- The browser version does not directly do system-level output routing like VB-CABLE desktop routing.

