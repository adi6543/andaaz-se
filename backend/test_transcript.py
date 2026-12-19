from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.agents.transcript import Edit, Review, merge_review, spoken_counts, voice_transcript
from app.config import Settings, get_settings
from app.main import app


class TranscriptTests(TestCase):
    def setUp(self):
        app.dependency_overrides[get_settings] = lambda: Settings(recipe_model_provider="bedrock")
        self.addCleanup(app.dependency_overrides.pop, get_settings)
        self.client = TestClient(app)
        self.addCleanup(self.client.close)

    @patch("app.agents.transcript._review")
    def test_context_and_offsets(self, review):
        review.return_value = Review(edits=["rakhne -> rakhein"], uncertain=["fizz", "boo"])
        source = "☕ Ek pain mein ded cup paani mede main plem pobaalane ke liye rakhne, fizz boo."
        data = self.client.post("/review-transcript", json={"transcript": source}).json()
        self.assertEqual(data["provider"], "bedrock")
        text = data["suggested"]
        self.assertIn("Ek pan mein dedh cup paani medium flame par ubaalne ke liye rakhein", text)
        self.assertEqual(data["questions"], [{"position": text.index("fizz"), "mention": "fizz boo"}])

    def test_no_invented_times_or_amounts(self):
        text = "2 cups, aadha inch, 5 minutes, bina sugar."
        review = Review(edits=[Edit(source=s, replacement=r) for s, r in [
            ("2 cups", "3 cups"), ("aadha inch", "ek inch"), ("5 minutes", "15 minutes"),
            ("bina sugar", "sugar"), ("butter", "oil")]])
        output, questions = merge_review(text, review)
        self.assertEqual(output, text)
        self.assertEqual(len(questions), 4)

    def test_uncertainty_beats_overlapping_edit(self):
        output, questions = merge_review("Ek cup salt.", Review(
            edits=[Edit(source="salt", replacement="malt")], uncertain=["salt"]))
        self.assertEqual(output, "Ek cup salt.")
        self.assertEqual(questions, [{"mention": "salt", "position": 7}])

    def test_ask_before_resolving_a_spoken_change(self):
        for source, first, last in [
            ("Beta, ek cup nahi, dedh cup paani.", "ek cup", "dedh cup"),
            ("Cook for 5 minutes, sorry, 3 minutes.", "5 minutes", "3 minutes"),
            ("एक कप नहीं, आधा कप दूध।", "एक कप", "आधा कप"),
        ]:
            text, questions = merge_review(source, Review())
            self.assertEqual(text, source)
            self.assertEqual(questions[0]["choices"], [first, last])
            self.assertEqual(questions[0]["position"], source.index(first))

    def test_separate_additions_are_not_corrections(self):
        text = "Ek cup paani aur aadha cup doodh. Do minute pakao."
        self.assertEqual(merge_review(text, Review()), (text, []))

    def test_hindi_timing_and_ingredient_context(self):
        text, _ = voice_transcript("Thodee si kutee huee adrak, to elaichi. To minatt kubaalen. "
                                   "Ado chammach cheeni. Deemee aajapar teen minatt pakaayein. "
                                   "Chaanakar chaanakar garamagaram parosein.")
        cleaned, inferred = spoken_counts(text)
        self.assertEqual(inferred, ["elaichi", "minute", "chammach"])
        for phrase in ("kuti hui adrak", "do elaichi", "do minute tak ubaalein", "do chammach cheeni",
                       "dheemi aanch par teen minute", "chhaan kar garam garam"):
            self.assertIn(phrase, cleaned)

    def test_single_ambiguous_to_not_assigned_a_count(self):
        text = "Pasand ho to elaichi daalna."
        self.assertEqual(spoken_counts(text), (text, []))

    def test_spoon_does_not_need_a_size(self):
        text = "Ek chammach chai patti daalo."
        review = Review(uncertain=["ek chammach"], edits=[Edit(source="Ek chammach", replacement="1 tsp")])
        self.assertEqual(merge_review(text, review), (text, []))

    @patch("app.agents.transcript._review", side_effect=TimeoutError())
    def test_offline_review_keeps_uncertain_quantity(self, review):
        result = self.client.post("/review-transcript", json={"transcript": "To chammach chaapatee daalo."}).json()
        self.assertEqual(result["provider"], "local-fallback")
        self.assertEqual(result["suggested"], "To chammach chai patti daalo.")
        self.assertEqual(result["questions"], [{"mention": "To", "position": 0}])

    @patch("app.agents.transcript._review")
    def test_local_mode_does_not_contact_bedrock(self, review):
        app.dependency_overrides[get_settings] = lambda: Settings(recipe_model_provider="mock")
        result = self.client.post("/review-transcript", json={"transcript": "Ek cup doodh."}).json()
        self.assertEqual(result["provider"], "local")
        review.assert_not_called()
