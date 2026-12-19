from unittest import TestCase
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.agents.recipe_agent import RecipeExtractionOutput
from app.agents.voice_recipe import Idea
from app.config import Settings, get_settings
from app.main import app
from app.schemas import Ingredient, TranscribeResponse
from test_audio import recording


class VoiceRecipeTests(TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.addCleanup(self.client.close)
        settings = Settings(recipe_model_provider="bedrock")
        app.dependency_overrides[get_settings] = lambda: settings
        self.addCleanup(app.dependency_overrides.pop, get_settings)
        self.milk = Ingredient(name="Milk", quantity="2", unit="cups")
        self.water = Ingredient(name="Water", quantity="1", unit="cup")
        self.base = RecipeExtractionOutput(title="Chai", cooking_time="Not specified",
                                           ingredients=[self.milk, self.water])

    def upload(self, speech, enabled=True):
        result = TranscribeResponse(provider="local", language="hi-IN", transcript=speech)
        with patch("app.main._transcribe", return_value=result), patch(
                "app.agents.recipe_agent._extract_structured", return_value=self.base):
            return self.client.post("/voice-recipe", params={"allow_suggestions": enabled},
                                    files={"file": ("note.wav", recording(), "audio/wav")})

    def test_chai_method_without_transcript(self):
        result = self.upload("Beta secret words. Chai. Ek cup nahi, do cup doodh aur ek cup paani.")
        self.assertEqual(result.status_code, 200)
        self.assertNotIn("secret words", result.text)
        self.assertNotIn("ek cup nahi", result.text)
        self.assertNotIn("transcript", result.json())
        self.assertTrue(result.json()["suggested_recipe"])
        self.assertTrue(result.json()["steps"])
        self.assertEqual(result.json()["ingredients"][-1]["quantity"], "2–3")

    @patch("app.agents.voice_recipe.suggest")
    def test_suggestions_off(self, suggest):
        result = self.upload("Chai, 2 cups milk and 1 cup water.", False)
        self.assertFalse(result.json()["suggested_recipe"])
        self.assertEqual(result.json()["steps"], [])
        suggest.assert_not_called()

    def test_crushed_ginger_keeps_spoken_preparation(self):
        self.base.ingredients.append(Ingredient(name="Ginger", quantity="a little", unit="grated"))
        self.base.steps = ["Add sliced ginger to the pot."]
        result = self.upload("Chai. Thodi si kuti hui adrak daalo.", False).json()
        self.assertEqual(result["ingredients"][-1]["name"], "Crushed ginger")
        self.assertEqual(result["ingredients"][-1]["unit"], "")
        self.assertEqual(result["steps"], ["Add crushed ginger to the pot."])

    @patch("app.agents.voice_recipe.suggest")
    def test_complete_recipe_stays_as_spoken(self, suggest):
        self.base.steps = ["Heat the milk and water."]
        result = self.upload("Heat two cups milk and one cup water.")
        self.assertEqual(result.json()["steps"], self.base.steps)
        self.assertFalse(result.json()["suggested_recipe"])
        suggest.assert_not_called()

    @patch("app.agents.voice_recipe.Agent")
    def test_keep_spoken_amount_and_tag_new_ingredients(self, agent):
        self.base.ingredients = [self.milk]
        self.base.title = "Haldi Doodh"
        agent.return_value.structured_output_async = AsyncMock(return_value=Idea(
            title="Turmeric Milk", evidence="Haldi Doodh",
            ingredients=[Ingredient(name="milk", quantity="3", unit="cups"),
                         Ingredient(name="Turmeric", quantity="1/2", unit="tsp")],
            steps=["Warm the milk and stir in the turmeric."]))
        result = self.upload("Haldi Doodh. Two cups of milk, no sugar.").json()
        self.assertTrue(result["suggested_recipe"])
        self.assertEqual(result["ingredients"][0]["quantity"], "2")
        self.assertTrue(result["ingredients"][1]["estimated"])

    @patch("app.agents.voice_recipe.Agent")
    def test_discard_excluded_suggestion(self, agent):
        agent.return_value.structured_output_async = AsyncMock(return_value=Idea(
            title="Chai", evidence="chai", ingredients=[self.milk], steps=["Add sugar and boil."]))
        result = self.upload("Chai, two cups milk, one cup water, no sugar.").json()
        self.assertFalse(result["suggested_recipe"])
        self.assertEqual(result["steps"], [])
