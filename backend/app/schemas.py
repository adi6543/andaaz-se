from typing import Literal, Optional
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    service: str
    transcriber_provider: str
    recipe_model_provider: str


class UploadAudioResponse(BaseModel):
    file_id: str
    filename: str
    saved_path: str
    content_type: Optional[str] = None
    size_bytes: int


class TranscribeRequest(BaseModel):
    file_id: Optional[str] = Field(
        default=None,
        description="Identifier returned by /upload-audio",
    )
    language: Literal["hi-IN", "en-IN"] = "hi-IN"


class AmountQuestion(BaseModel):
    ingredient: str
    mention: str
    position: int
    countable: bool


class TranscribeResponse(BaseModel):
    provider: str
    language: str
    transcript: str
    warning: Optional[str] = None
    questions: list[AmountQuestion] = Field(default_factory=list)


class Ingredient(BaseModel):
    name: str
    quantity: str
    unit: str


class CardIngredient(Ingredient):
    estimated: bool = False
    optional: bool = False


class ExtractRecipeRequest(BaseModel):
    model_config = {"str_strip_whitespace": True}
    transcript: str = Field(..., min_length=1, description="Hindi/Hinglish recipe transcript")
    allow_suggestions: bool = True
    voice_mode: bool = False


class RecipeCard(BaseModel):
    title: str
    ingredients: list[CardIngredient]
    steps: list[str]
    cooking_time: str
    provider: str
    chai_tip: str | None = None
    notes: list[str] = Field(default_factory=list)
    suggested_recipe: bool = False
