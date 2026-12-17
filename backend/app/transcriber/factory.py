from ..config import Settings
from .aws import AWSTranscriber
from .base import Transcriber
from .mock import MockTranscriber


def get_transcriber(settings: Settings) -> Transcriber:
    if settings.transcriber_provider == "aws":
        return AWSTranscriber(
            region=settings.aws_region,
            s3_bucket=settings.aws_s3_bucket,
        )
    return MockTranscriber()
