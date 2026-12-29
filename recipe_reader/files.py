"""Reads the JSON file. The usual recipe layout (schema.org), also when it comes a little different."""
import json
import re
from dataclasses import dataclass

from . import Problem


@dataclass
class Recipe:
    name: str
    ingredients: list
    steps: list
    category: str = ""
    description: str = ""
    note: str = ""
    servings: int = 0
    makes: str = ""  # when it isn't a number of people: "two loaves"
    prep_time: str = ""
    cook_time: str = ""


def read_file(content):
    """The content of a file (text or bytes) -> a list of recipes. Raises Problem when something is missing."""
    if isinstance(content, bytes):
        content = content.decode("utf-8-sig", "replace")
    content = re.sub(r"^\s*```\w*\s*|\s*```\s*$", "", content)  # copied out of a chat
    try:
        data = json.loads(content)
    except ValueError as error:
        raise Problem(f"This file isn't valid JSON (look at line {getattr(error, 'lineno', '?')}).") from None

    if isinstance(data, dict):
        data = data.get("@graph") or data.get("recipes") or [data]
    recipes = [_recipe(entry, number) for number, entry in enumerate(data if isinstance(data, list) else [], 1) if _is_recipe(entry, number)]
    if not recipes:
        raise Problem("There is no recipe in this file.")

    names = [recipe.name for recipe in recipes]
    twice = sorted({name for name in names if names.count(name) > 1})
    if twice:
        raise Problem("Twice in the same file: " + ", ".join(twice) + ".")
    return recipes


def _is_recipe(entry, number):
    if not isinstance(entry, dict):
        raise Problem(f"Number {number} in the file isn't a recipe.")
    kind = entry.get("@type")
    return not kind or "Recipe" in (kind if isinstance(kind, list) else [kind])


def _recipe(entry, number):
    ingredients = entry.get("recipeIngredient") or entry.get("ingredients") or []
    if isinstance(ingredients, str):
        ingredients = ingredients.splitlines()
    description, _, note = _text(entry.get("description")).partition("Notes: ")
    servings, makes = _servings(_first(entry.get("recipeYield")))
    recipe = Recipe(
        name=_text(entry.get("name")),
        ingredients=[_text(line) for line in ingredients if _text(line)],
        steps=_steps(entry.get("recipeInstructions") or entry.get("instructions")),
        category=_first(entry.get("recipeCategory")),
        description=description.strip(),
        note=note,
        servings=servings,
        makes=makes,
        prep_time=_time(_first(entry.get("prepTime"))),
        cook_time=_time(_first(entry.get("cookTime"))),
    )
    for what in ("name", "ingredients", "steps"):
        if not getattr(recipe, what):
            raise Problem(f"“{recipe.name or f'Recipe number {number}'}” has no {what}.")
    return recipe


def _text(value):
    if isinstance(value, dict):
        value = value.get("text") or value.get("name")
    return re.sub(r"\s+", " ", str(value or "")).strip()


def _first(value):
    if isinstance(value, list):
        value = value[0] if value else ""
    return _text(value)


def _steps(value):
    if isinstance(value, str):
        return [line.strip() for line in value.splitlines() if line.strip()]
    steps = []
    for step in value or []:
        if isinstance(step, dict) and step.get("itemListElement"):  # a chapter with its own steps
            steps += _steps(step["itemListElement"])
        elif _text(step):
            steps.append(_text(step))
    return steps


def _time(value):
    """PT1H30M -> 1 hour 30 min"""
    match = re.fullmatch(r"PT?(?:(\d+)H)?(?:(\d+)M)?(?:\d+S)?", value)
    if not match:
        return value
    hours, minutes = divmod(int(match[1] or 0) * 60 + int(match[2] or 0), 60)
    parts = [f"{hours} hour{'s' if hours != 1 else ''}" if hours else "", f"{minutes} min" if minutes else ""]
    return " ".join(part for part in parts if part)


def _servings(text):
    """ "4 people" -> 4. "12 rolls (for 6 people)" -> 6, and the text stays."""
    people = r"(?:people|persons|servings|portions|personer|porsjoner)"
    match = re.search(rf"(?:About |\(|^|for )(\d+) {people}", text, re.IGNORECASE) or re.fullmatch(r"(\d+)", text)
    only_a_number = re.fullmatch(rf"(?:About |for )?\d+(?: {people})?", text, re.IGNORECASE)
    return (int(match[1]) if match else 0), ("" if only_a_number else text)
