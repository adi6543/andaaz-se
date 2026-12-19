from ..config import Settings
from .aws import AWSTranscriber
from .base import Transcriber
from .local import LocalTranscriber
from .mock import MockTranscriber


def get_transcriber(settings: Settings) -> Transcriber:
    if settings.transcriber_provider == "aws":
        return AWSTranscriber(settings.aws_region)
    if settings.transcriber_provider == "mock":
        return MockTranscriber()
    return LocalTranscriber()
