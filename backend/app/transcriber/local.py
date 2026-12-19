import asyncio
import os
from functools import lru_cache
from pathlib import Path
from threading import Lock

import numpy as np

from .audio import read_audio
from .base import Transcriber, TranscribeResult

_lock = Lock()


@lru_cache(maxsize=1)
def _model():
    from faster_whisper import WhisperModel

    cache = Path(os.getenv("LOCALAPPDATA", Path.home() / ".cache")) / "AndaazSe" / "faster-whisper-small"
    source = str(cache) if (cache / "tokenizer.json").exists() else "small"
    return WhisperModel(source, device="cpu", compute_type="int8", cpu_threads=4)


def _speech_windows(audio):
    """Split long Hindi speech near pauses without dropping any samples."""
    rate = 16000
    if len(audio) <= 20 * rate:
        yield audio
        return
    frame = rate // 50
    blocks = audio[:len(audio) // frame * frame].reshape(-1, frame)
    energy = np.sqrt(np.mean(blocks ** 2, axis=1))
    quiet = energy <= np.percentile(energy, 28)
    gaps = np.flatnonzero(np.diff(np.r_[0, quiet.astype(int), 0])).reshape(-1, 2)
    pauses = [round((a + b) / 2) for a, b in gaps if b - a >= 10]
    count = round(len(audio) / (10 * rate))
    start = 0
    for n in range(1, count):
        target = round(n * len(energy) / count)
        nearby = [i for i in pauses if abs(i - target) <= 100]
        end = (min(nearby, key=lambda i: abs(i - target)) if nearby else
               target - 50 + int(energy[target-50:target+51].argmin())) * frame
        yield audio[start:end]
        start = end
    yield audio[start:]


def recognize(samples, language):
    with _lock:
        audio = samples.astype("float32") / 32768
        long_hindi = language == "hi-IN" and len(audio) > 20 * 16000
        prompt = (
                "बेटा, खाना बनाने का तरीका सुन लो। एक कप, डेढ़ कप, आधा कप, एक चम्मच, "
                "थोड़ा सा, धीमी आँच, अदरक, चाय पत्ती, दूध, चीनी, पानी, नमक, मिनट।"
        ) if language == "hi-IN" else None
        if long_hindi:
            from faster_whisper.vad import get_speech_timestamps
            prompt = ("खाना बनाने की विधि। सामग्री: प्याज़, इलायची, कुटी हुई अदरक, दूध, पानी, नमक, चीनी, "
                      "चाय पत्ती, हल्दी। मात्रा: एक कप, आधा कप, डेढ़ कप, चम्मच, मिनट। उबालें, धीमी आँच पर पकाएँ, छानकर परोसें।")
        parts = []
        for chunk in _speech_windows(audio) if long_hindi else (audio,):
            if long_hindi and not get_speech_timestamps(chunk):
                continue
            segments, _ = _model().transcribe(
                chunk, language=language.split("-")[0], initial_prompt=prompt,
                beam_size=5 if language == "hi-IN" and not long_hindi else 3,
                vad_filter=not long_hindi, condition_on_previous_text=False,
                **({"temperature": 0} if long_hindi else {}),
            )
            parts.extend(segments)
        # A low score is a reason to ask for review, not to discard the audio.
        uncertain = any(s.avg_logprob < -1.0 or s.compression_ratio > 2.4 for s in parts)
        return " ".join(s.text.strip() for s in parts).strip(), uncertain


class LocalTranscriber(Transcriber):
    provider_name = "local"

    async def transcribe(self, audio_path: str, language: str = "hi-IN") -> TranscribeResult:
        samples = await read_audio(audio_path)
        text, uncertain = await asyncio.to_thread(recognize, samples, language)
        warning = "I couldn’t make out part of the recording." if uncertain else None
        return TranscribeResult(self.provider_name, language, text, warning)
