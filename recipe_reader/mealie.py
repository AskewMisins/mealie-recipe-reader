"""Talks to Mealie. Only adds: it never changes or deletes a unit, a food or a recipe that was there before."""
import ipaddress
import json
import socket
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

from . import Problem
from .files import read_file
from .lines import Foods, split_line
from .words import NEW_UNITS, UNITS


VPN = ipaddress.ip_network("100.64.0.0/10")  # what Tailscale hands out


def key_would_be_readable(address):
    """True for http:// to an address on the internet: anybody on the way could read the key. At home or in a VPN it's fine."""
    url = urllib.parse.urlsplit(address)
    if url.scheme == "https":
        return False
    try:
        found = socket.getaddrinfo(url.hostname, None, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError):
        return False  # no such address: nothing is sent, and call() says so
    for *_, place in found:
        ip = ipaddress.ip_address(place[0].split("%")[0])
        ip = getattr(ip, "ipv4_mapped", None) or ip
        if ip.is_global and not (ip.version == 4 and ip in VPN):
            return True
    return False


@dataclass
class Result:
    added: list = field(default_factory=list)
    already_there: list = field(default_factory=list)
    new_foods: list = field(default_factory=list)
    plain_text: list = field(default_factory=list)  # lines that weren't understood
    wrong: list = field(default_factory=list)  # saved, but Mealie doesn't say the same as the file


class Mealie:
    def __init__(self, address, key):
        self.address = address.rstrip("/")
        self.key = key.strip()
        self._units = None
        self._foods = None

    # ---- the conversation with Mealie ----

    def call(self, method, path, body=None):
        request = urllib.request.Request(
            self.address + path,
            method=method,
            data=None if body is None else json.dumps(body).encode(),
            headers={"Authorization": "Bearer " + self.key, "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=60) as answer:
                text = answer.read().decode()
        except urllib.error.HTTPError as error:
            if error.code == 401:
                raise Problem("Mealie doesn't accept the key. Make a new one in Mealie and try again.") from None
            details = error.read()[:200].decode("utf-8", "replace")
            raise Problem(f"Mealie refused something ({error.code} at {path.split('?')[0]}): {details}") from None
        except OSError:
            raise Problem(f"Mealie doesn't answer at {self.address}.") from None
        try:
            return json.loads(text) if text else None
        except ValueError:
            raise Problem(f"There is something at {self.address}, but it isn't Mealie.") from None

    def everything(self, path):
        return self.call("GET", path + "?perPage=-1")["items"]

    # ---- units and foods ----

    def unit(self, name):
        """The unit in Mealie, found by any of its words. Made when it isn't there."""
        if self._units is None:
            self._units = {}
            for unit in self.everything("/api/units"):
                others = [alias["name"] for alias in unit.get("aliases") or []]
                for word in [unit["name"], unit.get("pluralName"), unit.get("abbreviation"), *others]:
                    if word:
                        self._units.setdefault(word.lower(), unit)
        for word in [name, *UNITS[name].split()]:
            if word in self._units:
                return self._units[word]

        plural, short, amount, of = NEW_UNITS.get(name, (name + "s", "", None, None))
        unit = self.call("POST", "/api/units", {
            "name": name, "pluralName": plural, "abbreviation": short, "pluralAbbreviation": short,
            "useAbbreviation": bool(short), "fraction": name in ("tablespoon", "teaspoon", "cup"),
            "standardQuantity": amount, "standardUnit": of, "aliases": [],
        })  # fmt: skip
        self._units[name] = unit
        return unit

    def foods(self):
        if self._foods is None:
            self._foods = {food["name"]: food for food in self.everything("/api/foods")}
        return self._foods

    def food(self, name, new):
        foods = self.foods()
        if name not in foods:
            foods[name] = self.call("POST", "/api/foods", {"name": name, "description": ""})
            new.append(name)
        return foods[name]

    # ---- recipes ----

    def split(self, lines):
        foods = Foods(self.foods().values())
        return [ingredient for line in lines for ingredient in split_line(line, foods)]

    def look(self, content):
        """What would happen with this file? Changes nothing."""
        there = {recipe["name"].lower() for recipe in self.everything("/api/recipes")}
        return [(recipe, recipe.name.lower() in there, self.split(recipe.ingredients)) for recipe in read_file(content)]

    def add(self, content):
        """The whole job for one file."""
        result = Result()
        there = {recipe["name"].lower() for recipe in self.everything("/api/recipes")}
        categories = {c["name"].lower(): c for c in self.everything("/api/organizers/categories")}
        for recipe in read_file(content):
            if recipe.name.lower() in there:
                result.already_there.append(recipe.name)
                continue
            category = None
            if recipe.category:
                key = recipe.category.lower()
                if key not in categories:
                    categories[key] = self.call("POST", "/api/organizers/categories", {"name": recipe.category})
                category = categories[key]
            self._add_one(recipe, category, result)
            there.add(recipe.name.lower())
        return result

    def _add_one(self, recipe, category, result):
        ingredients = self.split(recipe.ingredients)
        slug = self.call("POST", "/api/recipes", {"name": recipe.name})
        path = "/api/recipes/" + slug
        try:
            page = self.call("GET", path)
            page.update(
                description=recipe.description,
                recipeIngredient=[self._for_mealie(i, result.new_foods) for i in ingredients],
                recipeInstructions=[{"title": "", "text": step, "ingredientReferences": []} for step in recipe.steps],
                notes=[{"title": "Notes", "text": recipe.note}] if recipe.note else [],
                prepTime=recipe.prep_time or None,
                performTime=recipe.cook_time or None,
                recipeServings=recipe.servings,
                recipeYieldQuantity=0,
                recipeYield=recipe.makes,
                recipeCategory=[{k: category[k] for k in ("id", "name", "slug", "groupId") if k in category}] if category else [],
            )
            self.call("PUT", path, page)
        except Problem:
            self.call("DELETE", path)  # only the half recipe this program made a second ago
            raise

        difference = self._difference(self.call("GET", path), ingredients, recipe.steps)
        if difference:
            result.wrong.append(f"{recipe.name}: {difference}")
        result.plain_text += [i.original for i in ingredients if not i.food]
        result.added.append(recipe.name)

    def _for_mealie(self, ingredient, new_foods):
        return {
            "quantity": ingredient.amount,
            "unit": self.unit(ingredient.unit) if ingredient.unit else None,
            "food": self.food(ingredient.food, new_foods) if ingredient.food else None,
            "note": ingredient.note,
            "originalText": ingredient.original,
        }

    def _difference(self, page, ingredients, steps):
        """Reads the recipe back. Returns the first thing that isn't the same as in the file, or None."""
        saved = page["recipeIngredient"]
        if len(saved) != len(ingredients):
            return f"{len(saved)} ingredients instead of {len(ingredients)}"
        for want, got in zip(ingredients, saved):
            unit = self.unit(want.unit)["name"] if want.unit else None
            expected = (want.amount, unit, want.food or None, want.note)
            found = (round(got["quantity"] or 0, 3), (got["unit"] or {}).get("name"), (got["food"] or {}).get("name"), got["note"] or "")
            if expected != found:
                return "different: " + want.original
        if [step["text"] for step in page["recipeInstructions"]] != steps:
            return "the steps are different"
        return None
