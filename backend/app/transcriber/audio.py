import asyncio
import io
from pathlib import Path

import av
import numpy as np

RATE = 16000
MAX_SECONDS = 180


class AudioError(ValueError):
    pass


def decode(path: str) -> np.ndarray:
    """Decode only local audio bytes and bound the resampled output."""
    samples = bytearray()
    try:
        with av.open(io.BytesIO(Path(path).read_bytes()), options={
            "protocol_whitelist": "pipe", "format_whitelist": "wav,mp3,mov,matroska,ogg,flac,aac"
        }) as source:
            if not source.streams.audio:
                raise AudioError("No audio track found.")
            resampler = av.AudioResampler(format="s16", layout="mono", rate=RATE)
            for frame in source.decode(audio=0):
                frame.pts = None
                for chunk in resampler.resample(frame):
                    samples.extend(chunk.to_ndarray().tobytes())
                if len(samples) > RATE * 2 * MAX_SECONDS:
                    raise AudioError("Please use a recording under three minutes.")
            for chunk in resampler.resample(None):
                samples.extend(chunk.to_ndarray().tobytes())
    except av.error.FFmpegError as exc:
        raise AudioError("Cannot read this recording. Try WAV, MP3, M4A or WebM.") from exc
    if len(samples) < RATE:
        raise AudioError("Record at least half a second of speech.")
    return np.frombuffer(samples, dtype="<i2")


async def read_audio(path: str) -> np.ndarray:
    return await asyncio.to_thread(decode, path)
