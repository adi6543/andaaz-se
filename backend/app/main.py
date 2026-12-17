import uuid
from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .agents import extract_recipe_with_agent
from .config import Settings, get_settings
from .schemas import (
    ExtractRecipeRequest,
    HealthResponse,
    RecipeCard,
    TranscribeRequest,
    TranscribeResponse,
    UploadAudioResponse,
)
from .transcriber import get_transcriber

app = FastAPI(
    title="Andaaz Se API",
    description="Convert Hindi/Hinglish spoken cooking instructions into structured recipe cards.",
    version="0.1.0",
)

_initial_settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=_initial_settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse)
async def health(settings: Settings = Depends(get_settings)) -> HealthResponse:
    return HealthResponse(
        status="ok",
        service="andaaz-se-backend",
        transcriber_provider=settings.transcriber_provider,
        recipe_model_provider=settings.recipe_model_provider,
    )


@app.post("/upload-audio", response_model=UploadAudioResponse)
async def upload_audio(
    file: UploadFile = File(...),
    settings: Settings = Depends(get_settings),
) -> UploadAudioResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Audio filename is required.")

    suffix = Path(file.filename).suffix or ".webm"
    file_id = f"{uuid.uuid4().hex}{suffix}"
    target_path = settings.upload_dir / file_id

    contents = await file.read()
    if not contents:
        raise HTTPException(status_code=400, detail="Uploaded audio file is empty.")

    target_path.write_bytes(contents)

    return UploadAudioResponse(
        file_id=file_id,
        filename=file.filename,
        saved_path=str(target_path),
        content_type=file.content_type,
        size_bytes=len(contents),
    )


@app.post("/transcribe", response_model=TranscribeResponse)
async def transcribe_audio(
    payload: TranscribeRequest,
    settings: Settings = Depends(get_settings),
) -> TranscribeResponse:
    audio_path = ""
    if payload.file_id:
        candidate = (settings.upload_dir / Path(payload.file_id).name).resolve()
        if not candidate.exists():
            raise HTTPException(status_code=404, detail="Uploaded audio file not found.")
        audio_path = str(candidate)

    transcriber = get_transcriber(settings)
    try:
        result = await transcriber.transcribe(audio_path=audio_path, language=payload.language)
    except NotImplementedError as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from exc

    return TranscribeResponse(
        provider=result.provider,
        language=result.language,
        transcript=result.transcript,
    )


@app.post("/extract-recipe", response_model=RecipeCard)
async def extract_recipe(
    payload: ExtractRecipeRequest,
    settings: Settings = Depends(get_settings),
) -> RecipeCard:
    return await extract_recipe_with_agent(payload.transcript, settings)
