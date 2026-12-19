from unittest import TestCase
from unittest.mock import patch

from botocore.exceptions import ClientError
from fastapi.testclient import TestClient

from app.agents import recipe_agent
from app.agents.quality import short_steps
from app.config import Settings, get_settings
from app.main import app


class RecipeTests(TestCase):
    def setUp(self):
        self.client = TestClient(app)
        app.dependency_overrides[get_settings] = lambda: Settings(recipe_model_provider="bedrock")
        self.addCleanup(app.dependency_overrides.pop, get_settings)
        self.addCleanup(self.client.close)

    def test_blank_transcript(self):
        response = self.client.post("/extract-recipe", json={"transcript": "  "})
        self.assertEqual(response.status_code, 422)

    @patch.object(recipe_agent, "_extract_structured")
    def test_voice_note_uses_last_amount_without_questions(self, extract):
        extract.return_value = recipe_agent.RecipeExtractionOutput(
            title="Tea", ingredients=[{"name":"Water","quantity":"1.5","unit":"cups"}],
            steps=["Heat water"], cooking_time="Not specified")
        result = self.client.post("/extract-recipe", json={
            "voice_mode": True, "allow_suggestions": False,
            "transcript": "Beta, ek cup nahi, ded cup paani ubaal lo. Doodh daalo."})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(extract.await_args.args[0], "Beta, dedh cup paani ubaal lo. Doodh daalo.")
        self.assertIn("dedh cup", result.json()["notes"][0])

    @patch.object(recipe_agent, "_extract_structured")
    def test_voice_keeps_measured_water_and_drops_stray_action(self, extract):
        extract.return_value = recipe_agent.RecipeExtractionOutput(
            title="Soup", cooking_time="Not specified",
            ingredients=[{"name":"Potatoes","quantity":"2","unit":"pieces"}],
            steps=["Boil potatoes in water.", "Serve.", "Fluff"])
        result = self.client.post("/extract-recipe", json={
            "voice_mode":True, "transcript":"Boil two potatoes in one quart of water. Serve."})
        self.assertEqual(result.json()["steps"], ["Boil potatoes in water.", "Serve."])
        water = result.json()["ingredients"][1]
        self.assertEqual((water["name"], water["quantity"], water["unit"]), ("Water", "1", "quart"))

    @patch.object(recipe_agent, "_extract_structured")
    def test_unclear_garnish_does_not_block_voice_recipe(self, extract):
        extract.return_value = recipe_agent.RecipeExtractionOutput(
            title="Soup", cooking_time="5 minutes", unclear=True, uncertain_ingredients=["blorp"],
            ingredients=[{"name":"Potatoes","quantity":"2","unit":"pieces"},
                         {"name":"Blorp","quantity":"1","unit":"pinch"}],
            steps=["Boil potatoes.", "Serve with blorp."])
        result = self.client.post("/extract-recipe", json={
            "voice_mode":True, "transcript":"Boil two potatoes. Serve with blorp."})
        self.assertEqual(result.status_code, 200)
        self.assertEqual(result.json()["steps"], ["Boil potatoes."])
        self.assertEqual(len(result.json()["ingredients"]), 1)
        self.assertIn("incomplete", result.json()["notes"][0])

    @patch.object(recipe_agent, "_extract_structured")
    def test_unintelligible_voice_does_not_invent_recipe(self, extract):
        extract.return_value = recipe_agent.RecipeExtractionOutput(
            title="Unknown", cooking_time="Unknown", unclear=True, uncertain_ingredients=["blorp"])
        result = self.client.post("/extract-recipe", json={
            "voice_mode":True, "transcript":"Add some blorp."})
        self.assertEqual(result.status_code, 422)

    @patch.object(recipe_agent, "_extract_structured")
    def test_missing_names_before_amounts(self, extract):
        text = "🥛 Add [inaudible] to milk and stir in ???."
        response = self.client.post("/extract-recipe", json={"transcript": text})
        self.assertEqual(response.status_code, 422)
        detail = response.json()["detail"]
        self.assertEqual(detail["code"], "unclear_ingredients")
        self.assertEqual(detail["questions"], [
            {"mention": name, "position": text.index(name)} for name in ("[inaudible]", "???")
        ])
        extract.assert_not_called()

    @patch.object(recipe_agent, "add_estimates")
    @patch.object(recipe_agent, "_extract_structured")
    def test_uncertain_ingredient_prevents_guesses(self, extract, estimate):
        text = "Ek chammach JhamPulu daalo."
        extract.return_value = recipe_agent.RecipeExtractionOutput(
            title="Unknown", cooking_time="Not specified", unclear=True,
            uncertain_ingredients=["jhampulu", "jhampulu"])
        response = self.client.post("/extract-recipe", json={"transcript": text})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["questions"],
                         [{"mention": "JhamPulu", "position": text.index("JhamPulu")}])
        estimate.assert_not_called()

    @patch.object(recipe_agent, "_extract_structured")
    def test_unmatched_model_guess_is_never_inserted(self, extract):
        extract.return_value = recipe_agent.RecipeExtractionOutput(
            title="Tea", cooking_time="Not specified", uncertain_ingredients=["salt"])
        response = self.client.post("/extract-recipe", json={"transcript": "Mix one cup of salted butter."})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(response.json()["detail"]["code"], "unclear_recipe")
        self.assertNotIn("salt", response.text)

    @patch.object(recipe_agent, "_extract_structured")
    def test_unreadable_speech_skips_generation(self, extract):
        for text in ("blah " * 10, "दो कप पानी शका पार कषत near पहड conjugate औ systematic श ं थी"):
            result = self.client.post("/extract-recipe", json={"transcript": text})
            self.assertEqual(result.status_code, 422)
            self.assertEqual(result.json()["detail"]["code"], "unclear_recipe")
        extract.assert_not_called()

    @patch.object(recipe_agent, "_extract_structured")
    def test_uncertain_method_is_not_a_recipe(self, extract):
        extract.return_value = recipe_agent.RecipeExtractionOutput(
            title="Tea", ingredients=[{"name":"Ginger", "quantity":"1","unit":"tsp"}],
            steps=["Add a little teaspoon of ginger?"], cooking_time="Not specified")
        result = self.client.post("/extract-recipe", json={"transcript": "Making ginger tea"})
        self.assertEqual(result.status_code, 422)

    def test_short_steps_keep_amounts_and_timing(self):
        self.assertEqual(short_steps(["1. Add 0.5 cup milk. Then simmer for 5 minutes.", "Simmer for 5 minutes."]),
                         ["Add 0.5 cup milk.", "Simmer for 5 minutes."])

    def test_hindi_draft(self):
        draft = recipe_agent._heuristic_extract_recipe(
            "आज हम चाय बनाएंगे। एक कप पानी में आधा कप दूध डालें। पाँच मिनट उबालें।"
        )
        self.assertEqual(draft.title, "चाय")
        self.assertEqual(draft.cooking_time, "पाँच मिनट")
        self.assertEqual([i.quantity for i in draft.ingredients], ["1", "1/2"])

    def test_household_draft(self):
        draft = recipe_agent._heuristic_extract_recipe(
            "Dedh cup paani ubaal lo. Thodi si adrak aur ek chammach chai patti daal dena. Do minute pakao.")
        self.assertEqual([(i.name, i.quantity) for i in draft.ingredients],
                         [("Paani", "1.5"), ("Adrak", "a little"), ("Chai Patti", "1")])
        self.assertEqual(draft.cooking_time, "Do minute")

    @patch.object(recipe_agent, "_extract_structured")
    def test_excluded_sugar_blocks_card(self, extract):
        extract.return_value = recipe_agent.RecipeExtractionOutput(
            title="Tea", cooking_time="2 minutes", steps=["Stir in sugar"],
            ingredients=[{"name": "Sugar", "quantity":"1", "unit":"tsp"}])
        result = self.client.post("/extract-recipe", json={
            "transcript":"Ek cup doodh ubaalo. Cheeni mat daalna.", "allow_suggestions": False})
        self.assertEqual(result.status_code, 422)
        self.assertIn("leave out sugar", result.json()["detail"]["message"])

    @patch.object(recipe_agent, "_extract_structured")
    def test_invalid_output_retries_once(self, extract):
        tea = recipe_agent.RecipeExtractionOutput(
            title="Tea", ingredients=[{"name": "Milk", "quantity": "1", "unit": "cup"}],
            steps=["Heat milk"], cooking_time="Not specified")
        extract.side_effect = [ValueError("invalid output"), tea]
        response = self.client.post("/extract-recipe", json={"transcript": "Heat one cup of milk."})
        self.assertEqual(response.json()["provider"], "bedrock")
        self.assertEqual(extract.await_count, 2)

    @patch.object(recipe_agent, "_extract_structured")
    def test_invalid_output_twice_keeps_english_amounts(self, extract):
        extract.side_effect = ValueError("invalid output")
        response = self.client.post("/extract-recipe", json={
            "transcript": "Boil one cup of water with two teaspoons of tea leaves for three minutes."
        })
        self.assertEqual(extract.await_count, 2)
        self.assertEqual(response.json()["provider"], "local-fallback")
        self.assertEqual([(i["name"], i["quantity"], i["unit"]) for i in response.json()["ingredients"]],
                         [("Water", "1", "cup"), ("Tea Leaves", "2", "teaspoons")])

    @patch.object(recipe_agent, "_extract_structured")
    def test_expired_session_returns_labeled_draft(self, extract):
        extract.side_effect = ClientError(
            {"Error": {"Code": "ExpiredTokenException", "Message": "private detail"}},
            "ConverseStream",
        )
        response = self.client.post("/extract-recipe", json={
            "transcript": "Aaj hum chai banayenge. Ek cup doodh garam karo."
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["provider"], "local-fallback")
        self.assertEqual(response.json()["title"], "Chai")
        self.assertNotIn("private detail", response.text)
        extract.assert_awaited_once()
