"""Application settings and path resolution."""

import os
from pathlib import Path
from typing import List

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


class Settings:
    APP_NAME: str = "ChurnIQ — Telecom Customer Intelligence API"
    APP_VERSION: str = "1.0.0"
    API_PREFIX: str = "/api"

    DATA_PATH: Path = Path(
        os.getenv("CHURNIQ_DATA_PATH", str(PROJECT_ROOT / "data" / "WA_Fn-UseC_-Telco-Customer-Churn.csv"))
    )
    MODEL_PATH: Path = Path(
        os.getenv("CHURNIQ_MODEL_PATH", str(PROJECT_ROOT / "models" / "telco_churn_pipeline.joblib"))
    )
    DATABASE_URL: str = os.getenv(
        "CHURNIQ_DB_URL",
        f"sqlite:///{(PROJECT_ROOT / 'backend' / 'churniq.db').as_posix()}",
    )

    @property
    def cors_origins(self) -> List[str]:
        raw = os.getenv(
            "CHURNIQ_CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,https://*.vercel.app",
        )
        return [origin.strip() for origin in raw.split(",") if origin.strip()]


settings = Settings()
