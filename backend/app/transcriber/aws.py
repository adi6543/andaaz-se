import asyncio

from .audio import RATE, read_audio
from .base import Transcriber, TranscribeResult


class AWSTranscriber(Transcriber):
    provider_name = "aws"

    def __init__(self, region: str) -> None:
        self.region = region

    async def transcribe(self, audio_path: str, language: str = "hi-IN") -> TranscribeResult:
        from aws_sdk_transcribe_streaming.aio.client import AsyncTranscribeStreamingClient
        from aws_sdk_transcribe_streaming.models import (
            AudioEvent, AudioStreamAudioEvent, TranscriptResultStreamTranscriptEvent,
        )
        from smithy_http.aio.crt import AWSCRTHTTPClient

        pcm = (await read_audio(audio_path)).tobytes()
        parts = []
        async with AsyncTranscribeStreamingClient(
            region=self.region, transport=AWSCRTHTTPClient()
        ) as client, asyncio.timeout(220):
            async with await client.start_stream_transcription(
                language_code=language, media_sample_rate_hertz=RATE, media_encoding="pcm"
            ) as stream:
                async def send():
                    for offset in range(0, len(pcm), 3200):
                        event = AudioEvent(audio_chunk=pcm[offset:offset + 3200])
                        await stream.input_stream.send(AudioStreamAudioEvent(event))
                        await asyncio.sleep(0.1)
                    await stream.input_stream.close()

                async with asyncio.TaskGroup() as group:
                    group.create_task(send())
                    _, output = await stream.await_output()
                    async for event in output:
                        if isinstance(event, TranscriptResultStreamTranscriptEvent):
                            for result in event.value.transcript.results or []:
                                if not result.is_partial and result.alternatives:
                                    parts.append(result.alternatives[0].transcript)
        return TranscribeResult(self.provider_name, language, " ".join(parts).strip())
