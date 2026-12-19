import io
import wave
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

import numpy as np
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.main import app
from app.transcriber.local import _speech_windows


def recording():
    data = io.BytesIO()
    with wave.open(data, "wb") as audio:
        audio.setparams((1, 2, 8000, 0, "NONE", ""))
        audio.writeframes(bytes(16000))
    return data.getvalue()


class AudioTests(TestCase):
    def test_long_audio_split_preserves_every_sample(self):
        audio = np.random.default_rng(42).normal(size=29 * 16000 + 123).astype("float32")
        for second in (10, 20):
            audio[second * 16000 - 3200:second * 16000 + 3200] = 0
        pieces = list(_speech_windows(audio))
        self.assertEqual(len(pieces), 3)
        self.assertTrue(all(len(piece) < 15 * 16000 for piece in pieces))
        np.testing.assert_array_equal(np.concatenate(pieces), audio)

    def setUp(self):
        self.settings = Settings(transcriber_provider="local")
        app.dependency_overrides[get_settings] = lambda: self.settings
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        self.addCleanup(app.dependency_overrides.pop, get_settings)

    def send(self, data):
        return self.client.post("/transcribe-audio", files={"file": ("clip.wav", data, "audio/wav")})

    def test_invalid_recording(self):
        self.assertEqual(self.send(b"").status_code, 400)
        self.assertEqual(self.send(b"not audio").status_code, 422)

    @patch("app.transcriber.local.recognize", return_value=("Chai banayenge", False))
    def test_local_audio(self, recognize):
        response = self.send(recording())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["transcript"], "Chai banayenge")
        samples, language = recognize.call_args.args
        self.assertEqual(language, "hi-IN")
        self.assertEqual(len(samples), 16000)

    @patch("app.transcriber.local.recognize", return_value=("एक कप दूध और चीनी डालें। २ मिनट simmer करें।", False))
    def test_hinglish_keeps_numbers_and_question_positions(self, recognize):
        response = self.client.post("/transcribe-audio?script=hinglish",
                                    files={"file": ("clip.wav", recording(), "audio/wav")})
        data = response.json()
        self.assertEqual(data["transcript"], "Ek cup doodh aur cheeni daalein. 2 minute simmer karein.")
        self.assertEqual(len(data["questions"]), 1)
        self.assertEqual(data["questions"][0]["position"], data["transcript"].index("cheeni"))
        self.assertEqual(recognize.call_args.args[1], "hi-IN")

    @patch("app.transcriber.local.recognize", return_value=("एक छोटा चम्मच चीनी", False))
    def test_original_hindi_and_english_are_unchanged(self, recognize):
        self.assertEqual(self.send(recording()).json()["transcript"], "एक छोटा चम्मच चीनी")
        recognize.return_value = ("one cup of milk", False)
        response = self.client.post("/transcribe-audio?language=en-IN&script=hinglish",
                                    files={"file": ("clip.wav", recording(), "audio/wav")})
        self.assertEqual(response.json()["transcript"], "one cup of milk")

    @patch("app.transcriber.local.recognize", return_value=("", False))
    def test_silent_recording(self, recognize):
        self.assertEqual(self.send(recording()).status_code, 422)

    @patch("app.transcriber.aws.AWSTranscriber.transcribe", side_effect=PermissionError())
    @patch("app.transcriber.local.recognize", return_value=("Ek cup doodh", False))
    def test_aws_fallback_and_cleanup(self, recognize, aws):
        self.settings.transcriber_provider = "aws"
        response = self.send(recording())
        self.assertEqual(response.json()["provider"], "local-fallback")
        self.assertFalse(Path(aws.call_args.args[0]).exists())
