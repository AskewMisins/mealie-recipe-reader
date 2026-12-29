"""Splits one ingredient line into amount, unit, food and note.

No AI, only fixed rules: the same line always gives the same result. A line that isn't understood stays
plain text. It's never a guess at an amount.
"""
import re
from dataclasses import dataclass, field

from .words import FROM_THE_COOKING, MILLILITERS, NOT_A_FOOD_ALONE, SAID_IN_NOTE, SAME_FOOD, UNIT_OF, WHOLE_NAMES

FRACTIONS = {"½": ".5", "¼": ".25", "¾": ".75", "⅓": ".333", "⅔": ".667", "⅛": ".125"}
SIGNS = "".join(FRACTIONS)
NUMBER = r"(?:\d+\s*/\s*\d+|\d+(?:[.,]\d+)?)"


@dataclass
class Ingredient:
    amount: float
    unit: str  # a name from words.UNITS, or "" for none
    food: str  # "" means: plain text, everything is in the note
    note: str
    original: str

    def __post_init__(self):
        self.amount = round(self.amount, 3)
        self.note = re.sub(r"\s+", " ", self.note).strip(" ,;")


class Foods:
    """The foods Mealie knows, found by name, plural or other name."""

    def __init__(self, foods):
        self.names = {}
        for food in foods:
            others = [alias["name"] for alias in food.get("aliases") or []]
            for name in [food["name"], food.get("pluralName"), *others]:
                if name:
                    self.names.setdefault(name.lower(), food["name"])

    def find(self, text):
        """The name of the food these words are, or None."""
        text = text.lower().strip(" .")
        if text in SAME_FOOD:
            return SAME_FOOD[text]
        if text in NOT_A_FOOD_ALONE:
            return None
        singular = [re.sub(r"ies$", "y", text), re.sub(r"(?<=[osxh])es$", "", text), re.sub(r"s$", "", text)]
        for name in [text, *singular]:
            if name in self.names:
                return self.names[name]
            if name in SAME_FOOD:
                return SAME_FOOD[name]
            if name in WHOLE_NAMES:
                return name
            if name + " cheese" in self.names:
                return self.names[name + " cheese"]
        return None

    def find_inside(self, text):
        """The longest food in a few words, and the words that are left: "regular boiling potatoes" is potato."""
        words = text.split()
        for length in range(len(words), 0, -1):
            for start in range(len(words) - length, -1, -1):
                food = self.find(" ".join(words[start : start + length]))
                if food:
                    return food, " ".join(words[:start] + words[start + length :])
        return None, text


def split_line(line, foods):
    """One line of a recipe -> a list, because "Salt and pepper" is two ingredients."""
    original = line.strip()
    text = _write_fractions_as_numbers(original)
    plain_text = [Ingredient(0, "", "", original, original)]

    if re.search(r"\b(" + "|".join(FROM_THE_COOKING) + r")\b", text, re.IGNORECASE):
        return plain_text

    to_serve = re.match(r"^to serve:\s*(.+)$", text, re.IGNORECASE)
    if to_serve:
        found = [i for part in to_serve[1].split(",") for i in split_line(part.strip() + ", to serve", foods)]
        for ingredient in found:
            ingredient.original = original
        return found

    several = _several_without_amount(text, original, foods)
    if several:
        return several
    return _LineReader(text, original, foods).read() or plain_text


def _number(text):
    text = text.replace(" ", "").replace(",", ".")
    if "/" in text:
        above, below = text.split("/")
        return float(above) / float(below)
    return float(text)


def _write_fractions_as_numbers(text):
    text = re.sub(rf"(\d+)\s*([{SIGNS}])", lambda m: m[1] + FRACTIONS[m[2]], text)  # 1½ -> 1.5
    text = re.sub(rf"[{SIGNS}]", lambda m: "0" + FRACTIONS[m[0]], text)  # ½ -> 0.5
    return re.sub(r"(\d+) (\d)/(\d)", lambda m: f"{int(m[1]) + int(m[2]) / int(m[3]):.3f}", text)  # 1 1/2 -> 1.5


def _several_without_amount(text, original, foods):
    """ "Salt and pepper" or "Butter and flour, for a roux": one ingredient each, when every part is a known food."""
    if re.search(r"\d", text.split("(")[0]):
        return None
    end = re.search(r"\s*(\(.*|,\s*(?:for|to|last)\b.*)$", text)
    start = text[: end.start()] if end else text
    remark = end[0].strip(" ,").strip("()") if end else ""

    parts = [part.strip() for part in re.split(r",\s*|\s+and\s+|\s+og\s+", start)]
    if len(parts) < 2:
        return None
    result = []
    for part in parts:
        clean = re.sub(r"\s+(slice|stick)$", "", part, flags=re.IGNORECASE)
        clean = re.sub(r"^(a|an|grated|chopped)\s+", "", clean, flags=re.IGNORECASE)
        first, _, other = clean.partition(" or ")
        food = foods.find(first)
        if not food:
            return None
        left_out = [w for w in part.lower().split() if w not in clean.lower().split() and w not in ("a", "an")]
        notes = [" ".join(left_out), f"or {other}" if other else "", remark]
        result.append(Ingredient(0, "", food, "; ".join(n for n in notes if n), original))
    return result


@dataclass
class _LineReader:
    """Reads a line from left to right and takes away what it has understood."""

    text: str
    original: str
    foods: Foods
    amount: float = 0.0
    unit: str = ""
    notes: list = field(default_factory=list)

    def read(self):
        self._rewrite_unusual_starts()
        for step in (self._sum_of_two, self._juice_or_zest, self._amount_and_unit, self._pinch_or_splash, self._a_little):
            understood = step()
            if understood:
                break
        if self.text[:1] in "%°" and self.amount:
            return None
        return self._food()

    def _take(self, pattern, flags=re.IGNORECASE):
        """Takes the pattern off the start of the text."""
        match = re.match(pattern, self.text, flags)
        if match:
            self.text = self.text[match.end() :]
        return match

    # ---- the amount ----

    def _rewrite_unusual_starts(self):
        # a thin slice or two of bread
        match = self._take(r"^(?:an?\s+)?((?:thin|thick)\s+)?slice or two of\s+(?=.)")
        if match:
            self.text = "1-2 slices " + self.text
            if match[1]:
                self.notes.append(match[1].strip().lower())

        # 2 x 400 g canned tomatoes
        match = re.match(rf"^({NUMBER})\s*x\s*({NUMBER})\s*([^\W\d]+)\s+", self.text, re.IGNORECASE)
        if match and match[3].lower() in UNIT_OF:
            self.notes.append(f"{match[1]} x {match[2]} {match[3]}")
            self.text = f"{_number(match[1]) * _number(match[2]):g} {match[3]} " + self.text[match.end() :]

        # 1 can (400 g) tomatoes
        match = re.match(rf"^({NUMBER})\s+(\w+)\s+\(([^)]*\d[^)]*)\)\s+(?=\w)", self.text)
        if match and match[2].lower() in UNIT_OF:
            self.notes.append(match[3])
            self.text = f"{match[1]} {match[2]} " + self.text[match.end() :]

        if self._take(r"^(about|ca\.?|around|omtrent)\s+(?=\d)"):
            self.notes.append("about")

    def _sum_of_two(self):
        """1 tbsp + ½ tsp salt"""
        match = re.match(rf"^({NUMBER})\s*(\w+)\s*\+\s*({NUMBER})\s*(\w+)\s+", self.text)
        if not match:
            return False
        first, second = UNIT_OF.get(match[2].lower()), UNIT_OF.get(match[4].lower())
        if first not in MILLILITERS or second not in MILLILITERS:
            return False
        self.unit = min(first, second, key=MILLILITERS.get)
        total = _number(match[1]) * MILLILITERS[first] + _number(match[3]) * MILLILITERS[second]
        self.amount = total / MILLILITERS[self.unit]
        self.notes.append(" ".join(self.original.split()[:5]))
        self.text = self.text[match.end() :]
        return True

    def _juice_or_zest(self):
        """Juice of 1-2 lemons"""
        match = self._take(rf"^(juice|zest) (?:of|from) ({NUMBER})(?:\s*[-–]\s*({NUMBER}))?\s+")
        if not match:
            return False
        self.amount = _number(match[3] or match[2])
        self.notes.append(match[1].lower() + (f" of {match[2]}–{match[3]}" if match[3] else ""))
        return True

    def _amount_and_unit(self):
        """500 g, 2-3 large cloves of, 4. Of two amounts the bigger one counts, so there's enough."""
        match = self._take(rf"^({NUMBER})(?:\s*[-–]\s*({NUMBER}))?(?:\s*x\b)?\s*")
        if not match:
            return False
        self.amount = _number(match[2] or match[1])
        if match[2]:
            self.notes.append(f"{match[1]}–{match[2]}")

        unit = re.match(r"^(?:(whole|big|large|small)\s+)?([^\W\d]+)\.?(?:\s+(?:of|av)\b)?\s+(?=\S)", self.text, re.IGNORECASE)
        if unit and unit[2].lower() in UNIT_OF:
            self.unit = UNIT_OF[unit[2].lower()]
            self.text = self.text[unit.end() :]
            if match[2]:
                self.notes[-1] += " " + unit[2]
            if unit[1] and unit[1].lower() != "whole":
                self.notes.append(unit[1].lower())
        return True

    def _pinch_or_splash(self):
        """A good pinch of salt"""
        match = self._take(
            r"^(?:an?\s+)?((?:big|large|small|good)\s+)?(pinch|splash|spoonful|handful|klype|neve)\s+(?:of\s+|av\s+)?"
        )
        if not match:
            return False
        self.amount, self.unit = 1.0, UNIT_OF[match[2].lower()]
        if match[1]:
            self.notes.append(match[1].strip().lower())
        return True

    def _a_little(self):
        if self._take(r"^a little\s+"):
            self.notes.append("a little")
            return True
        return False

    # ---- the food ----

    def _food(self):
        cut = re.search(r"\s*[(,]", self.text)
        name = self.text[: cut.start()] if cut else self.text
        remark = self.text[cut.start() :] if cut else ""

        match = re.match(r"^(.+?)\s+(with|to taste|etter smak)\b(.*)$", name, re.IGNORECASE)
        if match and not self.foods.find(name):
            name = match[1]
            self.notes.append(match[2] + match[3])

        name, other = self._other_choice(name)
        if re.search(r"\d|\+|^(cm|mm)\b", name):  # "1 egg + 1 egg yolk", "20 cm sausage": not understood
            return None

        match = re.search(r"\s+to serve$|\s+for the .*$", name)
        if match:
            self.notes.append(match[0].strip())
            name = name[: match.start()]
        name = name.strip()

        # 2 garlic cloves
        match = re.match(r"^(\S+)\s+(cloves?|fedd|slices?|sprigs?|stalks?)$", name, re.IGNORECASE)
        if match and not self.unit and self.amount and self.foods.find(match[1]):
            self.unit = UNIT_OF[match[2].lower()]
            name = match[1]

        food, left = self._which_food(name)
        if not food:
            return None
        notes = [*self.notes, left[:1].lower() + left[1:], other, _without_brackets(remark)]
        return [Ingredient(self.amount, self.unit, food, "; ".join(n for n in notes if n), self.original)]

    def _other_choice(self, name):
        """ "butter or margarine": the first is the food, the rest goes in the note."""
        if name.lower() == "white wine or apple cider vinegar":
            return name, "or apple cider vinegar"
        other = ""
        if " or " in name and not self.foods.find(name):
            name, second = name.split(" or ", 1)
            other = f"or {second}"
        if " and " in name and not self.foods.find(name):
            name, second = name.split(" and ", 1)
            other = f"and {second} {other}".strip()
        return name, other

    def _which_food(self, name):
        food = self.foods.find(name)
        if food:
            if name.lower() in SAME_FOOD:
                return food, " ".join(w for w in name.lower().split() if w in SAID_IN_NOTE and w not in food.split())
            return food, ""
        food, left = self.foods.find_inside(name)
        if food:
            return food, left
        if name and len(name.split()) <= 3:  # short and unknown: a new food
            return name.lower(), ""
        return None, ""


def _without_brackets(remark):
    """ " (diced), rinsed" -> "diced, rinsed" """
    starts_with_bracket = remark.strip().startswith("(")
    text = re.sub(r"^\s*[(,]\s*", "", remark)
    if starts_with_bracket and text.endswith(")") and text.count("(") < text.count(")"):
        text = text[:-1]
    if text.count(")") > text.count("("):
        text = re.sub(r"\)\s*,", ",", text)
    if text.count(")") > text.count("("):
        text = re.sub(r"\)\s+", " ", text)
    return text.strip()
