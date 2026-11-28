"""Settings read from environment variables (see .env.example)."""

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    nebius_api_key: str = field(repr=False)
    nebius_base_url: str
    s3_endpoint_url: str
    s3_bucket: str
    s3_access_key_id: str = field(repr=False)
    s3_secret_access_key: str = field(repr=False)
    s3_region: str
    rag_app_url: str
    budget_cap_usd: float

    @classmethod
    def from_env(cls) -> "Settings":
        load_dotenv()
        return cls(
            nebius_api_key=os.getenv("NEBIUS_API_KEY", ""),
            nebius_base_url=os.getenv("NEBIUS_BASE_URL", ""),
            s3_endpoint_url=os.getenv("S3_ENDPOINT_URL", ""),
            s3_bucket=os.getenv("S3_BUCKET", ""),
            s3_access_key_id=os.getenv("S3_ACCESS_KEY_ID", ""),
            s3_secret_access_key=os.getenv("S3_SECRET_ACCESS_KEY", ""),
            s3_region=os.getenv("S3_REGION", ""),
            rag_app_url=os.getenv("RAG_APP_URL", ""),
            budget_cap_usd=float(os.getenv("BUDGET_CAP_USD") or "0.50"),
        )
