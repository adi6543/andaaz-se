from .base import Transcriber, TranscribeResult


class MockTranscriber(Transcriber):
    """Local mock transcriber returning a sample Hinglish grandmother recipe."""

    provider_name = "mock"

    SAMPLE_TRANSCRIPT = (
        "Beta, aaj hum Aloo Gobhi banayenge. Pehle kadhai mein do bade chammach "
        "sarson ka tel garam karo. Jab tel se dhuaan aane lage, usmein ek chammach "
        "jeera aur ek chutki hing daal do. Phir do medium pyaaz bareek kaat ke "
        "sunehra hone tak bhuno. Ab ek chammach adrak-lehsun ka paste daalo aur "
        "do minute chalao. Uske baad teen aloo aur ek chhota phool gobhi kaat ke "
        "daal do. Aadha chammach haldi, ek chammach dhaniya powder, aadha chammach "
        "laal mirch, aur swaad anusaar namak daalo. Sab acche se mix karke dhak "
        "do aur dheemi aanch par pandrah se bees minute pakne do. Aakhir mein "
        "thoda garam masala aur hara dhaniya daal ke garma-garam paroso."
    )

    async def transcribe(self, audio_path: str, language: str = "hi-IN") -> TranscribeResult:
        return TranscribeResult(
            provider=self.provider_name,
            language=language,
            transcript=self.SAMPLE_TRANSCRIPT,
        )
