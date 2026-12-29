"""python3 -m unittest discover tests      (needs no Mealie)"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from recipe_reader import Problem  # noqa: E402
from recipe_reader.files import read_file  # noqa: E402
from recipe_reader.lines import Foods, split_line  # noqa: E402

KNOWN = Foods([{"name": n, "pluralName": p, "aliases": []} for n, p in (
    ("potato", "potatoes"), ("garlic", ""), ("onion", "onions"), ("butter", ""), ("flour", ""), ("canned tomato", "canned tomatoes"),
    ("lemon", "lemons"), ("egg", "eggs"), ("parmesan cheese", ""), ("olive oil", ""), ("milk", ""), ("margarine", ""), ("chicken", ""),
)])  # fmt: skip

LINES = {
    "500 g potatoes": [(500, "gram", "potato", "")],
    "500g potatoes": [(500, "gram", "potato", "")],
    "½ dl milk": [(0.5, "deciliter", "milk", "")],
    "1½ dl milk": [(1.5, "deciliter", "milk", "")],
    "1 1/2 dl milk": [(1.5, "deciliter", "milk", "")],
    "1,5 dl melk": [(1.5, "deciliter", "milk", "")],
    "2 ss smør": [(2, "tablespoon", "butter", "")],
    "2 ts flour": [(2, "teaspoon", "flour", "")],
    "1 tbsp + 1 tsp flour": [(4, "teaspoon", "flour", "1 tbsp + 1 tsp")],
    "3 garlic cloves, crushed": [(3, "clove", "garlic", "crushed")],
    "2-3 onions": [(3, "", "onion", "2–3")],
    "2 x 400 g canned tomatoes": [(800, "gram", "canned tomato", "2 x 400 g")],
    "1 can (400 g) canned tomatoes": [(1, "can", "canned tomato", "400 g")],
    "Juice of 1 lemon": [(1, "", "lemon", "juice")],
    "2 large eggs": [(2, "", "egg", "large")],
    "100 g parmesan": [(100, "gram", "parmesan cheese", "")],
    "800 g regular boiling potatoes": [(800, "gram", "potato", "regular boiling")],
    "Salt and pepper": [(0, "", "salt", ""), (0, "", "pepper", "")],
    "Butter and flour, for the pan": [(0, "", "butter", "for the pan"), (0, "", "flour", "for the pan")],
    "50 g butter or margarine": [(50, "gram", "butter", "or margarine")],
    "a good pinch of salt": [(1, "pinch", "salt", "good")],
    "olive oil": [(0, "", "olive oil", "")],
    "1 chicken (about 1.5 kg), cut in pieces": [(1, "", "chicken", "about 1.5 kg, cut in pieces")],
}
STAY_PLAIN = ["1 egg + 1 egg yolk", "20 cm sausage", "The pan juices from the meat"]


class Lines(unittest.TestCase):
    def test_lines(self):
        for line, expected in LINES.items():
            with self.subTest(line):
                self.assertEqual([(i.amount, i.unit, i.food, i.note) for i in split_line(line, KNOWN)], expected)

    def test_not_understood_stays_plain_text(self):
        for line in STAY_PLAIN:
            with self.subTest(line):
                (found,) = split_line(line, KNOWN)
                self.assertEqual((found.amount, found.food, found.note), (0, "", line))

    def test_original_is_kept(self):
        for line in LINES:
            self.assertTrue(all(i.original == line for i in split_line(line, KNOWN)))


class Files(unittest.TestCase):
    GOOD = '{"name": "Soup", "recipeIngredient": ["1 onion"], "recipeInstructions": "Boil.\\nEat.", "recipeYield": "4 people", "cookTime": "PT1H30M"}'

    def test_one_recipe(self):
        (soup,) = read_file(self.GOOD)
        self.assertEqual((soup.name, soup.steps, soup.servings, soup.cook_time), ("Soup", ["Boil.", "Eat."], 4, "1 hour 30 min"))

    def test_copied_out_of_a_chat(self):
        self.assertEqual(len(read_file(f"```json\n[{self.GOOD}]\n```")), 1)

    def test_problems_in_plain_words(self):
        for content, words in (
            ("not json", "isn't valid JSON"),
            ("[]", "no recipe"),
            ('{"name": "Air", "recipeInstructions": "Breathe."}', "has no ingredients"),
            (f"[{self.GOOD}, {self.GOOD}]", "Twice in the same file"),
        ):
            with self.subTest(content[:20]), self.assertRaisesRegex(Problem, words):
                read_file(content)


if __name__ == "__main__":
    unittest.main()
