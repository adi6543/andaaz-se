import uuid
import logging
from tempfile import TemporaryDirectory
from typing import Literal
from pathlib import Path

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from .agents import extract_recipe_with_agent
from .agents.transcript import ReviewRequest, review_transcript, voice_transcript
from .agents.voice_recipe import make_voice_card
from .agents.quality import UnclearRecipe, check_transcript
from .agents.clarify import UnclearIngredients, check_ingredient_names
from .agents.estimates import required_amounts
from .transcriber.hinglish import to_hinglish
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
from .transcriber.audio import AudioError
from .transcriber.local import LocalTranscriber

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


async def _read_upload(file: UploadFile) -> bytes:
    limit = 20 * 1024 * 1024
    contents = await file.read(limit + 1)
    if len(contents) > limit:
        raise HTTPException(413, "Choose an audio file under 20 MB.")
    if not contents:
        raise HTTPException(400, "Uploaded audio file is empty.")
    return contents


@app.post("/upload-audio", response_model=UploadAudioResponse)
async def upload_audio(
    file: UploadFile = File(...),
    settings: Settings = Depends(get_settings),
) -> UploadAudioResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="Audio filename is required.")

    suffix = Path(file.filename).suffix.lower() or ".webm"
    if suffix not in {".wav", ".mp3", ".m4a", ".mp4", ".ogg", ".webm", ".flac", ".aac"}:
        raise HTTPException(415, "Unsupported audio format.")
    file_id = f"{uuid.uuid4().hex}{suffix}"
    target_path = settings.upload_dir / file_id

    contents = await _read_upload(file)

    target_path.write_bytes(contents)

    return UploadAudioResponse(
        file_id=file_id,
        filename=file.filename,
        saved_path=str(target_path),
        content_type=file.content_type,
        size_bytes=len(contents),
    )


@app.post("/transcribe-audio")
async def transcribe_upload(
    file: UploadFile,
    language: Literal["hi-IN", "en-IN"] = "hi-IN",
    script: Literal["original", "hinglish"] = "original",
    settings: Settings = Depends(get_settings),
) -> TranscribeResponse:
    contents = await _read_upload(file)
    with TemporaryDirectory() as folder:
        path = Path(folder) / "recording"
        path.write_bytes(contents)
        return await _transcribe(str(path), language, settings, script)


@app.post("/voice-recipe", response_model=RecipeCard)
async def voice_recipe(
    file: UploadFile,
    language: Literal["hi-IN", "en-IN"] = "hi-IN",
    script: Literal["original", "hinglish"] = "hinglish",
    allow_suggestions: bool = True,
    settings: Settings = Depends(get_settings),
) -> RecipeCard:
    speech = await transcribe_upload(file, language, script, settings)
    try:
        return await make_voice_card(speech, settings, allow_suggestions)
    except UnclearRecipe as exc:
        raise HTTPException(422, "I couldn’t identify the dish. Say its name or a few ingredients and try again.") from exc


@app.post("/transcribe", response_model=TranscribeResponse)
async def transcribe_audio(
    payload: TranscribeRequest,
    settings: Settings = Depends(get_settings),
) -> TranscribeResponse:
    audio_path = ""
    if payload.file_id:
        candidate = (settings.upload_dir / Path(payload.file_id).name).resolve()
        if candidate.parent != settings.upload_dir.resolve() or not candidate.is_file():
            raise HTTPException(status_code=404, detail="Uploaded audio file not found.")
        audio_path = str(candidate)

    elif settings.transcriber_provider != "mock":
        raise HTTPException(400, "Upload a recording first.")
    return await _transcribe(audio_path, payload.language, settings)


async def _transcribe(audio_path: str, language: str, settings: Settings, script: str = "original") -> TranscribeResponse:
    transcriber = get_transcriber(settings)
    try:
        try:
            result = await transcriber.transcribe(audio_path, language)
        except AudioError:
            raise
        except Exception as exc:
            if transcriber.provider_name != "aws":
                raise
            logging.getLogger(__name__).warning("AWS transcription failed (%s)", type(exc).__name__)
            result = await LocalTranscriber().transcribe(audio_path, language)
            result.provider = "local-fallback"
    except AudioError as exc:
        raise HTTPException(422, str(exc)) from exc
    except Exception as exc:
        logging.getLogger(__name__).error("Transcription failed (%s)", type(exc).__name__)
        raise HTTPException(503, "Speech recognition unavailable. Try the recording again in a moment.") from exc
    if not result.transcript.strip():
        raise HTTPException(422, "No speech detected. Try a clearer recording.")

    warning = result.warning
    try:
        check_transcript(result.transcript)
    except UnclearRecipe as exc:
        warning = str(exc)
    text = result.transcript
    if script == "hinglish" and language == "hi-IN":
        text = to_hinglish(text)
    return TranscribeResponse(
        warning=warning,
        questions=[] if warning else required_amounts(text),
        provider=result.provider,
        language=result.language,
        transcript=text,
    )


@app.post("/review-transcript")
async def review_audio_text(payload: ReviewRequest, settings: Settings = Depends(get_settings)):
    return await review_transcript(payload.transcript, settings)


@app.post("/extract-recipe", response_model=RecipeCard)
async def extract_recipe(
    payload: ExtractRecipeRequest,
    settings: Settings = Depends(get_settings),
) -> RecipeCard:
    try:
        if payload.voice_mode:
            text, notes = voice_transcript(payload.transcript)
            check_transcript(text)
            card = await extract_recipe_with_agent(text, settings, payload.allow_suggestions, voice_mode=True)
            card.notes.extend(notes)
            return card
        check_ingredient_names(payload.transcript)
        check_transcript(payload.transcript)
        questions = required_amounts(payload.transcript, payload.allow_suggestions)
        if questions:
            raise HTTPException(422, detail={
                "code": "missing_amounts",
                "questions": [q.model_dump() for q in questions],
            })
        return await extract_recipe_with_agent(payload.transcript, settings, payload.allow_suggestions)
    except UnclearIngredients as exc:
        raise HTTPException(422, detail={"code": "unclear_ingredients", "questions": exc.questions}) from exc
    except UnclearRecipe as exc:
        raise HTTPException(422, detail={"code": "unclear_recipe", "message": str(exc)}) from exc
