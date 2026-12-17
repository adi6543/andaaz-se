import json
import re
from typing import Any, AsyncGenerator, TypeVar

import httpx
from pydantic import BaseModel
from strands import Agent
from strands.models import BedrockModel, Model

from ..config import Settings
from ..schemas import Ingredient, RecipeCard

T = TypeVar("T", bound=BaseModel)

RECIPE_SYSTEM_PROMPT = (
    "You are Andaaz Se, an expert Indian culinary assistant. "
    "Convert a grandmother's spoken Hindi/Hinglish cooking instructions into a clean, "
    "structured recipe card with title, ingredients (name, quantity, unit), "
    "ordered steps, and estimated cooking_time."
)


class RecipeExtractionOutput(BaseModel):
    title: str
    ingredients: list[Ingredient]
    steps: list[str]
    cooking_time: str


_NUMBER_WORDS = {
    "ek": "1",
    "do": "2",
    "teen": "3",
    "chaar": "4",
    "paanch": "5",
    "chhe": "6",
    "aadha": "1/2",
    "aadhi": "1/2",
    "thoda": "a little",
    "thodi": "a little",
    "swaad anusaar": "to taste",
}

_KNOWN_UNITS = (
    "bade chammach|chhote chammach|chammach|tbsp|tsp|cup|cups|chutki|pinch|"
    "medium|chhota|bada|gram|grams|kg|ml|litre|liter|katori|pieces|piece"
)


def _extract_prompt_text(prompt: Any) -> str:
    if isinstance(prompt, str):
        return prompt
    if isinstance(prompt, list):
        parts: list[str] = []
        for item in prompt:
            if isinstance(item, dict):
                if "text" in item:
                    parts.append(str(item["text"]))
                elif "content" in item and isinstance(item["content"], list):
                    for block in item["content"]:
                        if isinstance(block, dict) and "text" in block:
                            parts.append(str(block["text"]))
        return "\n".join(parts)
    return str(prompt)


def _heuristic_extract_recipe(transcript: str) -> RecipeExtractionOutput:
    cleaned = " ".join(transcript.strip().split())
    sentences = [s.strip() for s in re.split(r"[.!?।]+", cleaned) if s.strip()]

    # Infer dish title
    title = "Dadi's Home-Style Recipe"
    if sentences:
        m = re.search(
            r"(?:aaj hum|hum|today we|banayenge|banate hain|recipe of|making)\s+([A-Za-z0-9\s\-']+?)(?:\s+banayenge|\s+banate|$)",
            sentences[0],
            re.IGNORECASE,
        )
        if m and m.group(1).strip():
            candidate = m.group(1).strip(" ,.-")
            if 2 <= len(candidate) <= 45:
                title = candidate.title()

    # Extract ingredients using Hinglish quantity + unit patterns
    ingredients: list[Ingredient] = []
    seen_names: set[str] = set()
    qty_pattern = (
        r"\b("
        + "|".join(_NUMBER_WORDS.keys())
        + r"|\d+(?:/\d+|\.\d+)?)\s+(?:("
        + _KNOWN_UNITS
        + r")\s+)?([A-Za-z\-]+(?:\s+[A-Za-z\-]+){0,2})"
    )

    for match in re.finditer(qty_pattern, cleaned, re.IGNORECASE):
        raw_qty = match.group(1).lower()
        qty = _NUMBER_WORDS.get(raw_qty, raw_qty)
        unit = (match.group(2) or ("taste" if raw_qty == "swaad anusaar" else "unit")).strip()
        raw_name = match.group(3).strip(" ,.-")
        # Skip time expressions or verbs caught by number words
        if any(t in raw_name.lower() for t in ("minute", "min", "ghanta", "hour", "second")):
            continue
        if any(v in raw_name.lower() for v in ("chalao", "bhuno", "pakne", "garam")):
            continue
        # Trim trailing Hinglish postpositions/verbs
        name = re.sub(
            r"\b(ka|ki|ke|ko|mein|daal|daalo|kaat|garam|bhuno|mix|paroso)\b.*$",
            "",
            raw_name,
            flags=re.IGNORECASE,
        ).strip(" ,.-")
        if len(name) < 2:
            continue
        key = name.lower()
        if key not in seen_names:
            seen_names.add(key)
            ingredients.append(Ingredient(name=name.title(), quantity=qty, unit=unit))

    if not ingredients:
        ingredients = [
            Ingredient(name="Main Ingredient (from transcript)", quantity="as needed", unit="andaaz se")
        ]

    # Cooking time detection
    time_match = re.search(
        r"(\b(?:\d+|pandrah|bees|das|paanch|tees)(?:\s*(?:se|to|-)\s*(?:\d+|bees|pachees|tees))?\s*(?:minutes?|mins?|ghanta|hours?))",
        cleaned,
        re.IGNORECASE,
    )
    cooking_time = time_match.group(1) if time_match else "25 mins"

    # Steps: skip purely introductory sentence if it only names the dish
    steps = sentences[1:] if len(sentences) > 1 and "banayenge" in sentences[0].lower() else sentences
    if not steps:
        steps = [cleaned]

    return RecipeExtractionOutput(
        title=title,
        ingredients=ingredients,
        steps=steps,
        cooking_time=cooking_time,
    )


class LocalMockModel(Model):
    """Local deterministic Strands Model for offline development without API keys."""

    _supports_structured_output = True

    def __init__(self, model_id: str = "andaaz-local-mock") -> None:
        self._config: dict[str, Any] = {"model_id": model_id}

    def update_config(self, **model_config: Any) -> None:
        self._config.update(model_config)

    def get_config(self) -> dict[str, Any]:
        return dict(self._config)

    async def structured_output(
        self,
        output_model: type[T],
        prompt: Any,
        system_prompt: str | None = None,
        **kwargs: Any,
    ) -> AsyncGenerator[dict[str, T | Any], None]:
        text = _extract_prompt_text(prompt)
        extracted = _heuristic_extract_recipe(text)
        yield {"output": output_model.model_validate(extracted.model_dump())}

    async def stream(
        self,
        messages: Any,
        tool_specs: Any = None,
        system_prompt: str | None = None,
        **kwargs: Any,
    ) -> AsyncGenerator[dict[str, Any], None]:
        text = _extract_prompt_text(messages)
        extracted = _heuristic_extract_recipe(text)
        payload = extracted.model_dump_json(indent=2)
        yield {"messageStart": {"role": "assistant"}}
        yield {"contentBlockStart": {"start": {}}}
        yield {"contentBlockDelta": {"delta": {"text": payload}}}
        yield {"contentBlockStop": {}}
        yield {"messageStop": {"stopReason": "end_turn"}}


class LocalOllamaModel(Model):
    """Local Ollama Strands Model using an OpenAI/Ollama HTTP endpoint."""

    _supports_structured_output = True

    def __init__(self, endpoint: str, model_id: str) -> None:
        self._config: dict[str, Any] = {"endpoint": endpoint.rstrip("/"), "model_id": model_id}

    def update_config(self, **model_config: Any) -> None:
        self._config.update(model_config)

    def get_config(self) -> dict[str, Any]:
        return dict(self._config)

    async def structured_output(
        self,
        output_model: type[T],
        prompt: Any,
        system_prompt: str | None = None,
        **kwargs: Any,
    ) -> AsyncGenerator[dict[str, T | Any], None]:
        text = _extract_prompt_text(prompt)
        url = f"{self._config['endpoint']}/api/chat"
        body = {
            "model": self._config["model_id"],
            "stream": False,
            "format": output_model.model_json_schema(),
            "messages": [
                {"role": "system", "content": system_prompt or RECIPE_SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, json=body)
            resp.raise_for_status()
            content = resp.json()["message"]["content"]
        parsed = output_model.model_validate(json.loads(content))
        yield {"output": parsed}

    async def stream(
        self,
        messages: Any,
        tool_specs: Any = None,
        system_prompt: str | None = None,
        **kwargs: Any,
    ) -> AsyncGenerator[dict[str, Any], None]:
        text = _extract_prompt_text(messages)
        url = f"{self._config['endpoint']}/api/chat"
        body = {
            "model": self._config["model_id"],
            "stream": False,
            "messages": [
                {"role": "system", "content": system_prompt or RECIPE_SYSTEM_PROMPT},
                {"role": "user", "content": text},
            ],
        }
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, json=body)
            resp.raise_for_status()
            content = resp.json()["message"]["content"]
        yield {"messageStart": {"role": "assistant"}}
        yield {"contentBlockStart": {"start": {}}}
        yield {"contentBlockDelta": {"delta": {"text": content}}}
        yield {"contentBlockStop": {}}
        yield {"messageStop": {"stopReason": "end_turn"}}


def build_recipe_model(settings: Settings) -> Model:
    provider = settings.recipe_model_provider
    if provider == "bedrock":
        return BedrockModel(
            model_id=settings.bedrock_model_id,
            region_name=settings.aws_region,
        )
    if provider == "ollama":
        return LocalOllamaModel(
            endpoint=settings.local_model_endpoint,
            model_id=settings.local_model_name,
        )
    return LocalMockModel()


async def extract_recipe_with_agent(transcript: str, settings: Settings) -> RecipeCard:
    model = build_recipe_model(settings)
    agent = Agent(
        model=model,
        system_prompt=RECIPE_SYSTEM_PROMPT,
        callback_handler=None,
    )
    prompt = (
        "Extract a structured recipe card from this Hindi/Hinglish cooking transcript:\n\n"
        f"{transcript}"
    )
    structured = await agent.structured_output_async(RecipeExtractionOutput, prompt)
    return RecipeCard(
        title=structured.title,
        ingredients=structured.ingredients,
        steps=structured.steps,
        cooking_time=structured.cooking_time,
        provider=settings.recipe_model_provider,
    )
