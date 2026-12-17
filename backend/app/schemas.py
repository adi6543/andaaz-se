from typing import Optional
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
    language: str = Field(default="hi-IN", description="BCP-47 language code")


class TranscribeResponse(BaseModel):
    provider: str
    language: str
    transcript: str


class Ingredient(BaseModel):
    name: str
    quantity: str
    unit: str


class ExtractRecipeRequest(BaseModel):
    transcript: str = Field(..., min_length=1, description="Hindi/Hinglish recipe transcript")


class RecipeCard(BaseModel):
    title: str
    ingredients: list[Ingredient]
    steps: list[str]
    cooking_time: str
    provider: str
