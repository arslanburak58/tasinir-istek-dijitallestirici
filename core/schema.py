"""Structured extraction schema. Vision output is bound to this via structured
outputs (`output_config.format`); never parse free text."""
from typing import Optional

from pydantic import BaseModel, Field


class Kalem(BaseModel):
    """A single requested material line, tied to the village it belongs to."""

    koy: str = Field(description="Köy/mahalle adı")
    malzeme_adi: str = Field(description="İstenen malzemenin adı")
    miktar: float = Field(description="Sayısal miktar")
    olcu_birimi: Optional[str] = Field(default=None, description="Ölçü birimi; yoksa boş")
    kodu: Optional[str] = Field(default=None, description="Taşınır kodu; yoksa boş")

    guven_koy: float = Field(ge=0, le=1, description="Köy adı güveni 0-1")
    guven_malzeme: float = Field(ge=0, le=1, description="Malzeme adı güveni 0-1")
    guven_miktar: float = Field(ge=0, le=1, description="Miktar güveni 0-1")


class Tutanak(BaseModel):
    """All line items extracted from one photo (may span multiple villages)."""

    kalemler: list[Kalem] = Field(default_factory=list)

