from .base import Transcriber, TranscribeResult


class AWSTranscriber(Transcriber):
    """Placeholder Amazon Transcribe implementation to be wired later."""

    provider_name = "aws"

    def __init__(self, region: str, s3_bucket: str) -> None:
        self.region = region
        self.s3_bucket = s3_bucket

    async def transcribe(self, audio_path: str, language: str = "hi-IN") -> TranscribeResult:
        raise NotImplementedError(
            "AWS Transcribe is not wired yet. Set TRANSCRIBER_PROVIDER=mock for local development."
        )
