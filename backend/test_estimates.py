import os
from unittest import TestCase
from unittest.mock import patch

import httpx
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.main import app
from app.agents.recipe_agent import RecipeExtractionOutput


@patch.dict(os.environ, {"GEMINI_API_KEY": "", "GOOGLE_API_KEY": ""})
class EstimateTests(TestCase):
    def setUp(self):
        self.client = TestClient(app)
        app.dependency_overrides[get_settings] = lambda: Settings(recipe_model_provider="mock")
        self.addCleanup(app.dependency_overrides.pop, get_settings)
        self.addCleanup(self.client.close)

    def ingredients(self, text):
        result = self.client.post("/extract-recipe", json={"transcript": text})
        self.assertEqual(result.status_code, 200)
        return {i["name"]: i for i in result.json()["ingredients"]}

    def test_chai(self):
        items = self.ingredients("Chai, 1 cup of water and 1 cup milk")
        self.assertEqual(len(items), 4)
        for name in ("Water", "Milk"):
            self.assertFalse(items[name]["estimated"])
        for name in ("Sugar", "Tea leaves"):
            self.assertEqual(items[name]["quantity"], "1")
            self.assertTrue(items[name]["estimated"])

    def test_ingredient_only_draft_has_no_fake_steps(self):
        result = self.client.post("/extract-recipe", json={"transcript": "Chai, 1 cup water and 1 cup milk"})
        self.assertEqual(result.json()["steps"], [])

    def test_text_estimates_do_not_break_a_card(self):
        card = RecipeExtractionOutput.model_validate({
            "title": "Chai", "cooking_time": "Not specified",
            "ingredients": [{"name":"Milk", "quantity":"1", "unit":"cup"}],
            "estimates": ["1 tsp tea leaves", "1 tsp sugar", {"bad": "data"}],
        })
        self.assertEqual([row.name for row in card.estimates], ["tea leaves", "sugar"])

    def test_hindi_scaling(self):
        items = self.ingredients("चाय। दो कप पानी और दो कप दूध।")
        self.assertEqual(items["Tea leaves"]["quantity"], "2")

    def test_conditional_tip_for_unspecified_dish(self):
        card = self.client.post("/extract-recipe", json={"transcript": "2cup of milk and 1 cup water"}).json()
        self.assertIn("2–3 tsp sugar", card["chai_tip"])
        self.assertEqual(len(card["ingredients"]), 2)

    def test_three_cup_chai(self):
        for text in ("Chai, 2 cups of milk and 1 cup water",
                     "Chai, do cup doodh aur ek cup paani, thodi si adrak",
                     "Chai. 2 cup milk and 1 cup water. Add sugar."):
            items = self.ingredients(text)
            self.assertEqual(items["Sugar"]["quantity"], "2–3")
            self.assertTrue(items["Sugar"]["estimated"])
            self.assertEqual(items["Tea leaves"]["quantity"], "1.5")

    def test_no_sugar_with_sweetener_or_exclusion(self):
        for phrase in ("ek chammach gur", "cheeni mat daalna", "without sugar", "add honey"):
            items = self.ingredients("Chai, 2 cup milk and 1 cup water. " + phrase)
            self.assertNotIn("Sugar", items)

    def test_no_estimates_when_disabled(self):
        response = self.client.post("/extract-recipe", json={
            "transcript": "Chai. 2 cup milk and 1 cup water", "allow_suggestions": False})
        self.assertEqual(len(response.json()["ingredients"]), 2)
        self.assertIsNone(response.json()["chai_tip"])

    def test_restrictions(self):
        for restriction in ("no sugar", "bina chini", "चीनी नहीं"):
            items = self.ingredients("Chai, 1 cup water, 1 cup milk, " + restriction)
            self.assertNotIn("Sugar", items)

    def test_preserve_sugar(self):
        items = self.ingredients("Chai, 1 cup water, 1 cup milk, 3 tsp sugar")
        self.assertEqual(items["Sugar"]["quantity"], "3")
        self.assertFalse(items["Sugar"]["estimated"])

    @patch("app.agents.estimates.httpx.AsyncClient.post")
    def test_google_addition_and_measured_quantity(self, post):
        os.environ["GEMINI_API_KEY"] = "fake"
        result = '[{"name":"Rice","quantity":"9","unit":"cups"},{"name":"Water","quantity":"2","unit":"cups"}]'
        post.return_value = httpx.Response(200, request=httpx.Request("POST","https://example.org"),
            json={"candidates":[{"content":{"parts":[{"text":result}]}}]})
        items = self.ingredients("Making rice. 1 cup rice.")
        self.assertEqual(items["Rice"]["quantity"], "1")
        self.assertTrue(items["Water"]["estimated"])
        self.assertEqual(items["Water"]["quantity"], "2")

    @patch("app.agents.estimates.httpx.AsyncClient.post", side_effect=httpx.ReadTimeout("offline"))
    def test_google_timeout(self, post):
        os.environ["GEMINI_API_KEY"] = "fake"
        self.assertEqual(self.ingredients("Chai 1 cup water, 1 cup milk")["Sugar"]["quantity"], "1")
