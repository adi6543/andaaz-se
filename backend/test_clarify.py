from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.agents.clarify import amount_questions
from app.config import Settings, get_settings
from app.main import app
from test_audio import recording


class ClarificationTests(TestCase):
    def setUp(self):
        self.client = TestClient(app)
        app.dependency_overrides[get_settings] = lambda: Settings(transcriber_provider="local",recipe_model_provider="bedrock")
        self.addCleanup(app.dependency_overrides.pop, get_settings)
        self.addCleanup(self.client.close)

    def voice(self, text, uncertain=False):
        with patch("app.transcriber.local.recognize", return_value=(text, uncertain)):
            return self.client.post("/transcribe-audio", files={"file":("clip.wav",recording(),"audio/wav")}).json()

    def test_hindi_followup(self):
        text = "एक कप पानी में दूध डालकर उबालो।"
        result = self.voice(text)
        self.assertEqual(result["questions"], [{"mention":"दूध","ingredient":"milk","position":text.index("दूध"),"countable":False}])

    def test_review_first(self):
        result = self.voice("Add milk to chai", True)
        self.assertTrue(result["warning"])
        self.assertEqual(result["questions"], [])

    def test_quantities_and_exclusions(self):
        for text in ("one cup of milk", "दूध आधा कप", "1/2 cup milk", "250ml milk",
                     "ek cup doodh", "दो कप दूध", "do bade chammach sarson ka tel",
                     "bina chini", "no sugar", "चीनी नहीं", "milk 200 ml", "two onions",
                     "Boil 1 cup water. Strain the water."):
            with self.subTest(text=text):
                self.assertEqual(amount_questions(text), [])

    def test_multiple_questions(self):
        items = amount_questions("Heat some milk, then add sugar. Stir the milk.")
        self.assertEqual([q.ingredient for q in items], ["milk","sugar"])

    def test_narrated_soup_measurements(self):
        self.assertEqual(amount_questions(
            "One pound each of carrots and potatoes, one Spanish onion, "
            "one ounce of butter, one pint of milk and a quart of water."), [])
        self.assertEqual([q.ingredient for q in amount_questions(
            "One pound of carrots and potatoes.")], ["potatoes"])

    def test_household_measures_do_not_require_numbers(self):
        for text in ("Thoda sa doodh", "ek mutthi chawal", "thodi si cheeni",
                     "dahi andaaz se", "एक मुट्ठी चावल", "थोड़ी सी चीनी"):
            self.assertEqual(amount_questions(text), [], text)

    @patch("app.agents.recipe_agent._extract_structured")
    def test_no_guess_when_amount_is_missing(self, extract):
        response = self.client.post("/extract-recipe",json={"transcript":"Chai. Add milk to 1 cup water."})
        self.assertEqual(response.status_code,422)
        self.assertEqual(response.json()["detail"]["questions"][0]["ingredient"],"milk")
        extract.assert_not_called()

    @patch("app.agents.recipe_agent.add_estimates")
    def test_skip_estimates_after_review(self, estimates):
        app.dependency_overrides[get_settings] = lambda: Settings(recipe_model_provider="mock")
        response = self.client.post("/extract-recipe", json={
            "transcript":"Chai. Heat 1 cup water and 1/2 cup milk.", "allow_suggestions":False,
        })
        self.assertEqual(response.status_code,200)
        estimates.assert_not_called()
