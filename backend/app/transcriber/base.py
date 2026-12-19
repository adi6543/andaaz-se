from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class TranscribeResult:
    provider: str
    language: str
    transcript: str
    warning: str | None = None


class Transcriber(ABC):
    """Swappable audio transcription interface."""

    provider_name: str = "base"

    @abstractmethod
    async def transcribe(self, audio_path: str, language: str = "hi-IN") -> TranscribeResult:
        """Transcribe an audio file at `audio_path` and return a TranscribeResult."""
        raise NotImplementedError
