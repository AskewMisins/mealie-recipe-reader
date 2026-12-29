"""The words this program knows. Add your own here, nothing else has to change."""

# Every unit: its name in Mealie, and the words people write for it. English and Norwegian.
UNITS = {
    "tablespoon": "tbsp tablespoon tablespoons spoonful ss spiseskje spiseskjeer",
    "teaspoon": "tsp teaspoon teaspoons ts teskje teskjeer",
    "liter": "l liter liters litre litres",
    "deciliter": "dl deciliter deciliters",
    "centiliter": "cl centiliter centiliters",
    "milliliter": "ml milliliter milliliters millilitre millilitres",
    "kilogram": "kg kilo kilos kilogram kilograms",
    "gram": "g gr gram grams",
    "cup": "cup cups",
    "ounce": "oz ounce ounces",
    "pound": "lb lbs pound pounds",
    "pack": "pack packs packet packets pakke pakker",
    "bottle": "bottle bottles flaske flasker",
    "can": "can cans tin tins boks bokser",
    "clove": "clove cloves fedd",
    "head": "head heads bulb bulbs",
    "bunch": "bunch bunches bunt bunter",
    "sprig": "sprig sprigs kvist kvister",
    "slice": "slice slices skive skiver",
    "stalk": "stalk stalks",
    "sheet": "sheet sheets",
    "drop": "drop drops",
    "handful": "handful handfuls neve",
    "pinch": "pinch pinches klype",
    "splash": "splash splashes",
    "": "piece pieces stk",  # "2 pieces of ginger" is just 2
}
UNIT_OF = {word: unit for unit, words in UNITS.items() for word in words.split()}

# How a unit is made when Mealie doesn't have it: plural, short form, how much it is, and of what.
NEW_UNITS = {
    "tablespoon": ("tablespoons", "tbsp", 15, "milliliter"),
    "teaspoon": ("teaspoons", "tsp", 5, "milliliter"),
    "liter": ("liters", "l", 1, "liter"),
    "deciliter": ("deciliters", "dl", 100, "milliliter"),
    "centiliter": ("centiliters", "cl", 10, "milliliter"),
    "milliliter": ("milliliters", "ml", 1, "milliliter"),
    "kilogram": ("kilograms", "kg", 1, "kilogram"),
    "gram": ("grams", "g", 1, "gram"),
    "cup": ("cups", "", 1, "cup"),
    "ounce": ("ounces", "oz", 1, "ounce"),
    "pound": ("pounds", "lb", 1, "pound"),
    "bunch": ("bunches", "", None, None),
    "pinch": ("pinches", "", None, None),
    "splash": ("splashes", "", None, None),
}

# Needed to add "1 tbsp + ½ tsp" together.
MILLILITERS = {"tablespoon": 15, "teaspoon": 5, "liter": 1000, "deciliter": 100, "centiliter": 10, "milliliter": 1}

# Different words for the same food, so it becomes one line on the shopping list.
SAME_FOOD = {
    # English
    "aluminum foil": "aluminium foil",
    "chicken pieces": "chicken",
    "chopped tomatoes": "canned tomato",
    "cloudberries": "cloudberry",
    "curry powder": "curry",
    "dates": "date",
    "dry pasta": "pasta",
    "dry yeast": "yeast",
    "feta": "feta cheese",
    "fine salt": "salt",
    "large egg": "egg",
    "large eggs": "egg",
    "neutral oil": "oil",
    "parmesan": "parmesan cheese",
    "rice vinegar": "rice wine vinegar",
    "sugar snaps": "sugar snap pea",
    "wheat flour": "flour",
    "white wine or apple cider vinegar": "white wine vinegar",
    "whole milk": "milk",
    # Norwegian
    "agurk": "cucumber",
    "egg": "egg",
    "eple": "apple",
    "epler": "apple",
    "fløte": "cream",
    "gjær": "yeast",
    "gulrot": "carrot",
    "gulrøtter": "carrot",
    "hakkede tomater": "canned tomato",
    "hvetemel": "flour",
    "hvitløk": "garlic",
    "kjøttdeig": "minced beef",
    "kremfløte": "heavy cream",
    "kylling": "chicken",
    "laks": "salmon",
    "løk": "onion",
    "mel": "flour",
    "melk": "milk",
    "multer": "cloudberry",
    "olivenolje": "olive oil",
    "ost": "cheese",
    "potet": "potato",
    "poteter": "potato",
    "potetmel": "potato starch",
    "ris": "rice",
    "sitron": "lemon",
    "sitroner": "lemon",
    "smør": "butter",
    "sukker": "sugar",
    "tomater": "tomato",
    "torsk": "cod",
    "tørrgjær": "yeast",
    "vann": "water",
}

# Foods Mealie may not know, but that are one thing and shouldn't be cut in half.
WHOLE_NAMES = {
    "aluminium foil", "coarse salt", "fat", "ginger", "paprika", "pepper", "pork neck", "pork tenderloin",
    "red sauce", "salt", "sea salt", "seasoning", "stock", "vanilla sugar",
    "brunost", "grøtris", "julegløgg", "kålrot", "pinnekjøtt", "risgrøt", "rømme", "tyttebær",
}

# Said in the note when the food gets its short name: "large eggs" is "egg", with the note "large".
SAID_IN_NOTE = {"large", "dry", "whole", "neutral", "fine", "pieces"}

# Never a food by itself here: in "garlic cloves" it isn't the spice.
NOT_A_FOOD_ALONE = {"clove", "cream of tartar"}

# Comes from the cooking, so there's nothing to buy. Such a line stays plain text.
FROM_THE_COOKING = ("drippings", "pan juices", "kraft", "liquid for")
