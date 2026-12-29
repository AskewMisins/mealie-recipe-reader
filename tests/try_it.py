#!/usr/bin/env python3
"""Tries everything against a real, EMPTY test Mealie. Never use your own one: it adds and deletes things.

    docker run -d --name mealie-test -p 127.0.0.1:9926:9000 ghcr.io/mealie-recipes/mealie:latest
    (its first start takes a minute or two)
    python3 tests/try_it.py http://127.0.0.1:9926
    docker rm -f mealie-test
"""
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from recipe_reader import Problem  # noqa: E402
from recipe_reader.mealie import Mealie  # noqa: E402

ADDRESS = sys.argv[1]
WEEK = (Path(__file__).parent.parent / "examples" / "week.json").read_bytes()
failed = 0


def check(what, good, details=""):
    global failed
    failed += not good
    print(("ok    " if good else "WRONG ") + what, "" if good else details)


def problem(work):
    try:
        work()
    except Problem as error:
        return str(error)
    return ""


# The name and password every new Mealie starts with. If they don't work, this isn't a test Mealie.
login = urllib.parse.urlencode({"username": "changeme@example.com", "password": "MyPassword"}).encode()
with urllib.request.urlopen(ADDRESS + "/api/auth/token", login) as answer:
    mealie = Mealie(ADDRESS, json.load(answer)["access_token"])
if mealie.everything("/api/recipes"):
    sys.exit("There are recipes in this Mealie. Use an empty one.")
if not mealie.everything("/api/foods"):
    for what in ("foods", "units"):
        mealie.call("POST", "/api/groups/seeders/" + what, {"locale": "en-US"})
units_before = {u["id"]: u for u in mealie.everything("/api/units")}
foods_before = {f["id"]: f["name"] for f in mealie.everything("/api/foods")}

mealie.look(WEEK)
check("looking changes nothing", not mealie.everything("/api/recipes") and len(mealie.everything("/api/foods")) == len(foods_before))

result = mealie.add(WEEK)
check("three recipes added, all the same as in the file", len(result.added) == 3 and not result.wrong, result)
check("every line understood", not result.plain_text, result.plain_text)
again = Mealie(ADDRESS, mealie.key).add(WEEK)
check("a second time nothing is added", not again.added and len(again.already_there) == 3, again)

units_after = {u["id"]: u for u in mealie.everything("/api/units")}
foods_after = {f["id"]: f["name"] for f in mealie.everything("/api/foods")}
check("units that were there are untouched", all(units_after.get(i) == u for i, u in units_before.items()))
check("foods that were there are untouched", all(foods_after.get(i) == n for i, n in foods_before.items()))

recipes = mealie.everything("/api/recipes")
week = mealie.call("POST", "/api/households/shopping/lists", {"name": "Test"})
path = "/api/households/shopping/lists/" + week["id"]
mealie.call("POST", path + "/recipe", [{"recipeId": r["id"], "recipeIncrementQuantity": 1} for r in recipes])
items = mealie.call("GET", path)["listItems"]
amounts = {i["food"]["name"]: (round(i["quantity"], 2), (i["unit"] or {}).get("name")) for i in items}
for food, amount in {"potato": (1.5, "kilogram"), "garlic": (10, "clove"), "cream": (6, "deciliter"), "lemon": (3, None)}.items():
    check(f"the list adds up: {food}", amounts.get(food) == amount, amounts.get(food))
check("every food is on the list once", len(amounts) == len(items), len(items))

strange = json.dumps({"name": "Strange", "recipeIngredient": ["1 egg + 1 egg yolk", "3 dragon fruit"], "recipeInstructions": ["Mix."]})
result = mealie.add(strange)
check("a line it doesn't understand is kept as text", result.plain_text == ["1 egg + 1 egg yolk"], result)
check("a wrong key gives a clear message", "key" in problem(lambda: Mealie(ADDRESS, "wrong").add(WEEK)))
check("no Mealie there gives a clear message", "doesn't answer" in problem(lambda: Mealie("http://127.0.0.1:9", "x").add(WEEK)))

print("\nAll good" if not failed else f"\n{failed} went wrong")
sys.exit(failed > 0)
