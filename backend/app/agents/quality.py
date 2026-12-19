"""Check the transcript and the generated method before showing a recipe."""
import re

from ..schemas import RecipeCard


class UnclearRecipe(ValueError):
    """The user can fix the transcript or make another recording."""


def check_transcript(text: str) -> None:
    words = re.findall(r"[a-z\u0900-\u0963]+", text.casefold())
    if len(words) < 2 or not any(len(w) > 1 for w in words):
        raise UnclearRecipe("Please include the ingredients and how you cook them.")
    if len(words) >= 8 and len(set(words)) <= len(words) / 4:
        raise UnclearRecipe("The transcript repeats the same words. We couldn’t follow the recipe.")
    # Torn words at script boundaries are different from switching languages between words.
    broken = re.findall(r"[a-z][\u0900-\u0963]|[\u0900-\u0963][a-z]", text, re.I)
    detached = re.search(r"\s[\u0900-\u0903\u093e-\u094d]", text)
    if len(broken) >= 3 or (detached and (broken or len(re.findall(r"[a-z]{3,}", text, re.I)) >= 3)):
        raise UnclearRecipe("Several words ran together. We couldn’t follow the cooking steps.")


def short_steps(lines: list[str]) -> list[str]:
    steps = []
    for line in lines:
        line = re.sub(r"^\s*(?:(?:step\s*)?\d+[.):]\s+|[-•*]\s*)", "", line, flags=re.I)
        for point in re.split(r"(?<=[.!।])\s+|;\s+|\n+", line):
            point = re.sub(r"^(?:next|first|finally|then),?\s+", "", point.strip(), flags=re.I)
            point = " ".join(point.split())
            if not point or not any(c.isalpha() for c in point):
                continue
            if re.search(r"\?|\b(?:unclear|inaudible|unintelligible|not specified|unknown ingredient)\b", point, re.I):
                raise UnclearRecipe("A cooking step was unclear. Please check the action and ingredient.")
            point = point[0].upper() + point[1:]
            if not steps or point.casefold() != steps[-1].casefold():
                steps.append(point)
    return steps


def check_card(card: RecipeCard, transcript: str) -> None:
    if not card.title.strip() or not card.ingredients or any(
        not item.name.strip() or re.search(r"\?|main ingredient \(from transcript\)|\b(unknown|unclear|inaudible)\b", item.name, re.I)
        for item in card.ingredients
    ):
        raise UnclearRecipe("We couldn’t identify the ingredients. Say each name with its amount.")
    card.steps = short_steps(card.steps)
    if len(card.steps) == 1 and card.steps[0].casefold().strip(" .।") == transcript.casefold().strip(" .।"):
        # A local fallback can echo an ingredient list as if it were a method.
        if not re.search(r"\b(boil|heat|fry|add|mix|blend|cook|stir|simmer|serve|pour|bake|roast|cut|chop|saute|sauté|grind|whisk|steam|mash|strain|combine|toss|daalo|dalo|karo|bhuno|pakao|ubalo|lo)\b|उबाल|डाल|मिला|पका|गरम|गर्म|काट|भून|पीस|छान", transcript, re.I):
            card.steps = []
    if card.steps and any(len(s.split()) > 35 for s in card.steps):
        raise UnclearRecipe("We couldn’t separate the cooking steps. Try one action per sentence.")
