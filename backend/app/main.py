"""AirSense AI API.

Live AQI ingestion and model inference will be added after the data provider
and the supplied model artifact have been inspected and validated.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="AirSense AI API",
    description="Backend API for live air-quality monitoring and AQI prediction.",
    version="0.1.0",
)

# Local development origins. Production origins will be configured via env vars.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {
        "name": "AirSense AI API",
        "status": "running",
        "stage": "initial_scaffold",
    }


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "api": "available",
        "live_data": "not_configured",
        "ml_model": "not_loaded",
    }
