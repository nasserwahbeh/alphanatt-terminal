"""
AlphaNatt Terminal - FastAPI Backend
=====================================
Production-grade API serving trading signals and analytics data.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import sys
import os

# Add parent directory to path to import existing modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from routers import emrs, dca, fair_value, composite_fair_value, liquidation, seasonality, metrics, iv_heatmap, vwap_momentum
from logging_config import get_logger

log = get_logger("main")

# Environment configuration
IS_PRODUCTION = os.getenv("RAILWAY_ENVIRONMENT") == "production" or os.getenv("ENV") == "production"

# CORS allowed origins - restrict in production
CORS_ORIGINS = [
    "https://alphanatt.com",
    "https://www.alphanatt.com",
    "https://alphanatt-terminal.vercel.app",
    "https://alphanatt-terminal-production.up.railway.app",
] if IS_PRODUCTION else ["*"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    env = "production" if IS_PRODUCTION else "development"
    log.info(f"AlphaNatt Backend starting in {env} mode...")
    yield
    log.info("AlphaNatt Backend shutting down...")


app = FastAPI(
    title="AlphaNatt Terminal API",
    description="Production-grade quantitative trading analytics API",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS configuration - environment-aware
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=IS_PRODUCTION,  # Allow credentials in production with specific origins
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)

# Mount routers
app.include_router(emrs.router, prefix="/api/emrs", tags=["EMRS"])
app.include_router(dca.router, prefix="/api/dca", tags=["DCA Engine"])
app.include_router(fair_value.router, prefix="/api/fair-value", tags=["Fair Value"])
app.include_router(composite_fair_value.router, prefix="/api/composite-fair-value", tags=["Composite Fair Value"])
app.include_router(liquidation.router, prefix="/api/liquidation", tags=["Liquidation"])
app.include_router(seasonality.router, prefix="/api/seasonality", tags=["Seasonality"])
app.include_router(metrics.router, prefix="/api/metrics", tags=["BTC Metrics"])
app.include_router(iv_heatmap.router, prefix="/api/iv-heatmap", tags=["IV Heatmap"])
app.include_router(vwap_momentum.router, prefix="/api/vwap-momentum", tags=["VWAP Momentum"])


@app.get("/")
async def root():
    """Health check endpoint."""
    return {
        "status": "online",
        "service": "AlphaNatt Terminal API",
        "version": "1.0.0",
    }


@app.get("/health")
async def health():
    """Health check for Railway/Docker."""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
