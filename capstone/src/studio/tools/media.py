"""Typed GPU media tools. Stubs until Modules 1 and 2.

Each tool will submit a Nebius Job or call an Endpoint, write its output to object
storage and return the key plus timing and cost, so the manifest and cost ledger
can record them.
"""

from pydantic import BaseModel


class MediaResult(BaseModel):
    key: str  # object storage key of the asset
    seconds: float
    cost_usd: float
    model: str


class ImageRequest(BaseModel):
    prompt: str
    width: int = 1280
    height: int = 720
    seed: int = 0


class NarrationRequest(BaseModel):
    text: str
    voice: str = "default"
    language: str = "en"


def generate_image(req: ImageRequest) -> MediaResult:
    raise NotImplementedError("Module 1: image model on a Nebius Job or Endpoint")


def narrate(req: NarrationRequest) -> MediaResult:
    raise NotImplementedError("Module 1: TTS model on a Nebius Job or Endpoint")


def transcribe(audio_key: str) -> str:
    raise NotImplementedError("Module 4: Whisper for the narration check")
