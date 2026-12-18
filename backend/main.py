"""ChurnIQ FastAPI application entry point."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.api.routers import (
    analytics,
    customers,
    dashboard,
    health,
    models,
    predictions,
    retention,
)
from backend.core.config import settings
from backend.database.db import Base, engine
from backend.services.analytics_service import get_model_performance_data, get_scored_dataset
from backend.services.prediction_service import get_model_pipeline

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("churniq")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize SQLite tables and warm-load ML model + dataset once at startup."""
    logger.info("Creating database tables if needed...")
    Base.metadata.create_all(bind=engine)
    logger.info("Loading ML pipeline from %s...", settings.MODEL_PATH)
    get_model_pipeline()
    logger.info("Scoring dataset from %s...", settings.DATA_PATH)
    get_scored_dataset()
    get_model_performance_data()
    logger.info("ChurnIQ backend startup complete.")
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for router in (
    health.router,
    dashboard.router,
    analytics.router,
    customers.router,
    predictions.router,
    models.router,
    retention.router,
):
    app.include_router(router, prefix=settings.API_PREFIX)
