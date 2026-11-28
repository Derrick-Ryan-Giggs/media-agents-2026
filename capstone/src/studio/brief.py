"""The input record: one explainer to produce."""

import re
from typing import Literal

from pydantic import BaseModel, Field


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


class Brief(BaseModel):
    fiscal_year: str = Field(pattern=r"^FY\d{4}$", examples=["FY2023"])
    topic: str = Field(min_length=3)
    audience: Literal["general", "investor"] = "general"
    format: str = "60s-16x9"
    budget_cap_usd: float = Field(default=0.50, gt=0)
    language: str = "en"

    @property
    def record_id(self) -> str:
        """Stable id used for object storage prefixes and manifests."""
        return f"{self.fiscal_year.lower()}-{slugify(self.topic)}-{self.audience}"
