# Recipe reader for Mealie

**Puts recipes into your own Mealie with every ingredient split up, so the shopping list adds up by itself. No AI, no account, and nothing goes anywhere else.**

![Keep it at home. Home network or VPN only. Never open to the internet. Use it at your own risk, there is no guarantee.](docs/safety.svg)

![The same three recipes on two shopping lists. Without this program: 23 loose lines, with potatoes and garlic in several places. With it: 15 lines that add up, sorted by kind](docs/guide/before-after.jpg)

[Why I made it](#why-i-made-it) · [Set it up](#set-it-up) · [Plan a week](#plan-a-week) · [What it understands](#what-it-understands) · [What isn't tested](#what-isnt-tested)

> [!WARNING]
> **Keep your Mealie at home.** Use it on your home network, or from outside through a VPN like Tailscale or WireGuard. If you open it to the internet anyway, that's at your own risk, and nobody can promise that it's safe.

## Why I made it

[Mealie](https://mealie.io) is a cookbook that runs on your own server. You plan the week, and it makes the shopping list. That's how you buy what you need, instead of a third bag of potatoes that goes bad.

But it can only add things up when it knows what they are. When I put in my recipes from a file, "1 kg potatoes" was just a piece of text. So a week of dinners gives a list with potatoes in three places, and you add it up yourself.

This program reads each line the way you would: **1**, **kilogram**, **potato**. Then Mealie does the rest:

- **One line for each food.** 1 kg on Monday and 500 g on Wednesday is 1½ kg on the list.
- **Cooking for two instead of four?** Change the number of servings, and the amounts change along.
- **Plan dinners that share things.** Half a bunch of parsley left? You see it before you buy, not after.

Mealie can also split ingredients itself, one recipe at a time, and you look over each one. This is for when you have a whole file full of them.

## Set it up

You need **Mealie**, and a computer with **Python 3** that can reach it (I use 3.12). Nothing else has to be installed. It takes about ten minutes.

### 1. Get the program

Download it: the green button **Code** above, then **Download ZIP**, and unpack it. Or in a terminal:

```bash
git clone https://github.com/AskewMisins/mealie-recipe-reader
cd mealie-recipe-reader
```

### 2. Make a key in Mealie

![Mealie's profile page with two numbered outlines](docs/guide/1-profile.jpg)

1. Click your name.
2. Scroll down and click **Manage Your API Tokens**.

![The page API Tokens with two numbered outlines](docs/guide/2-key.jpg)

1. Give it a name, like "Recipe reader".
2. Click **Generate**, and copy the long text. Mealie only shows it once.

> [!IMPORTANT]
> **This key can do everything you can do in Mealie.** Don't share it and don't put it online. If you ever lose it, delete it on this same page and make a new one.

### 3. Tell the program where your Mealie is

Make a copy of `settings.example.ini`, call it `settings.ini`, and fill in two lines:

```ini
[mealie]
address = http://192.168.1.20:9925
key = the long text from step 2
```

The address is what you see in the browser when Mealie is open, without anything after the port number.

`http://` is fine at home or in a VPN. For an address on the internet the program wants `https://`, because otherwise others could read your key on the way. It stops before it sends anything.

### 4. Look first

```bash
python3 add_recipes.py --look examples/week.json
```

This changes nothing. It shows how every line would be read:

```text
Garlic chicken with potatoes
      800 gram        chicken thigh
        6 clove       garlic                   crushed
        1 kilogram    potato
        2 tablespoon  olive oil
        1             lemon
```

### 5. Put them in

```bash
python3 add_recipes.py examples/week.json
```

It puts them in one by one, reads each one back and compares it with the file. A recipe with a name that's already in Mealie is skipped, so you can run the same file twice.

The three example recipes are easy to delete again in Mealie.

## Plan a week

This part is Mealie itself, but it's what it was all for.

1. Open **Shopping Lists** and make a list.
2. Open **Meal Planner**, and add your dinners to the days.
3. Put the whole week on the list:

![The meal planner with two numbered outlines: the menu at the top right, and Add All to List](docs/guide/3-plan.jpg)

Click the three dots at the top right (1), then **Add All to List** (2), and choose your list. Every dinner you see on the page goes on it, so set the dates first.

In Mealie 3.33 the line **Add Week to List** stayed grey for me. **Add All to List** does the same job.

## Your own recipes

A file looks like this. One recipe, or many between `[` and `]`:

```json
[
  {
    "name": "Lemon pasta",
    "recipeCategory": "Dinner",
    "recipeYield": "4 people",
    "prepTime": "PT10M",
    "cookTime": "PT15M",
    "recipeIngredient": ["400 g dry pasta", "2 lemons", "3 dl cream"],
    "recipeInstructions": ["Boil the pasta.", "Mix it all."]
  }
]
```

Only the name, the ingredients and the steps have to be there. It's the same layout most recipe websites use ([schema.org](https://schema.org/Recipe)), so many programs can make it. I ask an AI chat to type out my recipes like this. Then **read the amounts yourself**, because an AI can get them wrong.

## What it understands

| In the file | Amount | Unit | Food | Note |
|---|---|---|---|---|
| 500g potatoes | 500 | gram | potato | |
| 1 1/2 dl milk, 1½ dl milk, 1,5 dl melk | 1.5 | deciliter | milk | |
| 3 garlic cloves, crushed | 3 | clove | garlic | crushed |
| 2-3 onions | 3 | | onion | 2–3 |
| 2 x 400 g canned tomatoes | 800 | gram | canned tomato | 2 x 400 g |
| 1 tbsp + 1 tsp flour | 4 | teaspoon | flour | 1 tbsp + 1 tsp |
| Juice of 1 lemon | 1 | | lemon | juice |
| 50 g butter or margarine | 50 | gram | butter | or margarine |
| Salt and pepper | | | salt, pepper | becomes two lines |

- **It never guesses.** A line it doesn't understand, like "1 egg + 1 egg yolk", stays plain text, and it tells you which ones.
- **English and Norwegian.** All the words are in one file, [`recipe_reader/words.py`](recipe_reader/words.py). Add your own there, no other code has to change.
- **Of "2–3" it takes the 3,** so there's enough. The note still says 2–3.

## What does it change in my Mealie?

It only adds: recipes, and the foods, units and categories they need. It never changes or deletes anything that was there before. The only thing it can delete is its own half-finished recipe, when something goes wrong in the middle.

It talks to your Mealie and to nothing else.

**Make a backup first** if you have many recipes in there: open `/admin/backups` after the address of your Mealie, as administrator.

## It doesn't work?

| What it says | What to do |
|---|---|
| Mealie doesn't answer | Open the address from `settings.ini` in the browser on the same computer. Does it open there? |
| Mealie doesn't accept the key | Make a new one (step 2) and copy all of it |
| This file isn't valid JSON | Usually a comma is missing, or there's one too many. Look at the line it names |
| A food is there twice, like "spring onion" and "scallion" | Add the word to `SAME_FOOD` in `words.py`. In Mealie you can merge the two: your name, then **Manage Data**, then **Foods** |
| "Not understood, kept as plain text" | The recipe is fine, but that line doesn't add up. Change it in Mealie, or write it another way in the file |

## What isn't tested

- **Only Mealie 3.33.** A newer one can work differently.
- **I ran it on Linux, with Python 3.12.** It should work on Windows and a Mac too, but I haven't tried.
- **About 30 of my own recipes, with 146 different ingredient lines.** Yours will have words it doesn't know yet.
- **Only a new Mealie in English.** If your foods and units have names in another language, it can make new ones next to them.
- **Pictures don't come along.** Add them in Mealie.

## What's coming

This project isn't abandoned. I use it at home, and this is what I want next.

- **More words and languages.**
- **Send a file from your phone** instead of using a terminal. I have that at home, but it isn't ready for others.
- **Fix recipes that are already in Mealie,** not only new ones.

What changed so far is in the [list of changes](CHANGELOG.md).

## Can I help?

**Ideas and bug reports: yes, please.** [Open an issue](https://github.com/AskewMisins/mealie-recipe-reader/issues) with the ingredient line that went wrong. Found a weak spot? [Tell me in private](SECURITY.md).

**Code: not for now.** This gets a key to your Mealie. I don't want to answer for something a stranger hid in it, so I don't take code from others. That's no judgement about you.

**Want to do it your own way?** Go ahead. Make your own copy, change it and share it.

## For programmers

| Part | What it is |
|---|---|
| `add_recipes.py` | The command |
| `recipe_reader/files.py` | Reads the JSON file |
| `recipe_reader/lines.py` | Splits a line into amount, unit, food and note |
| `recipe_reader/words.py` | The words it knows |
| `recipe_reader/mealie.py` | Talks to Mealie |

- **Test the rules:** `python3 -m unittest discover tests`
- **Test everything:** `tests/try_it.py`, with an **empty** Mealie. The first lines of the file say how. Never use that on your own Mealie.

## How it was made

I'm not a programmer. I decided what it should do, tried it on my own recipes and sent it back when a line was read wrong. [Claude](https://claude.com/claude-code) wrote the code.

## Free to use

[MIT licence](LICENSE): use it, change it, share it.

This isn't an official Mealie project. Mealie belongs to the [people who make it](https://github.com/mealie-recipes/mealie).
