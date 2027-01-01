#!/usr/bin/env python3
"""Puts recipes from a JSON file into your own Mealie.

    python3 add_recipes.py --look recipes.json     shows what it would do, changes nothing
    python3 add_recipes.py recipes.json            does it

The address and the key of your Mealie are in the file settings.ini (see settings.example.ini).
"""
import argparse
import configparser
import sys
from pathlib import Path

from recipe_reader import Problem
from recipe_reader.mealie import Mealie, key_would_be_readable

SETTINGS = Path(__file__).with_name("settings.ini")


def connect():
    settings = configparser.ConfigParser(interpolation=None)
    if not settings.read(SETTINGS, encoding="utf-8"):
        raise Problem("There is no settings.ini yet. Copy settings.example.ini and fill it in.")
    try:
        address, key = settings["mealie"]["address"], settings["mealie"]["key"]
    except KeyError as missing:
        raise Problem(f"settings.ini has no line for {missing}.") from None
    if not address.startswith(("http://", "https://")):
        raise Problem("The address in settings.ini has to start with http:// or https://")
    if key_would_be_readable(address):
        raise Problem(
            "This address is on the internet and starts with http://, so others could read your key on the way.\n"
            "Use your Mealie's address at home or in your VPN, or an address with https://. Nothing was sent."
        )
    return Mealie(address, key)


def show(mealie, content):
    for recipe, already_there, ingredients in mealie.look(content):
        print(f"\n{recipe.name}" + ("   (already in Mealie, will be skipped)" if already_there else ""))
        for i in ingredients:
            if i.food:
                amount = f"{i.amount:g}" if i.amount else "-"
                print(f"  {amount:>7} {i.unit:<11} {i.food:<24} {i.note}")
            else:
                print(f"        ? stays plain text:   {i.original}")
    print("\nNothing was changed. Run it again without --look to add them.")


def add(mealie, content):
    result = mealie.add(content)
    for title, names in (
        ("Added", result.added),
        ("Already there, skipped", result.already_there),
        ("New foods made in Mealie", result.new_foods),
        ("Not understood, kept as plain text", result.plain_text),
        ("LOOK AT THESE, Mealie saved something else", result.wrong),
    ):
        if names:
            print(f"{title} ({len(names)}):")
            for name in names:
                print("  " + name)
    return 1 if result.wrong else 0


def main():
    parser = argparse.ArgumentParser(description="Puts recipes from a JSON file into Mealie.")
    parser.add_argument("file", type=Path, help="the JSON file with one or more recipes")
    parser.add_argument("--look", action="store_true", help="only show what would happen")
    options = parser.parse_args()
    try:
        content = options.file.read_bytes()
        mealie = connect()
        return show(mealie, content) if options.look else add(mealie, content)
    except FileNotFoundError:
        return f"There is no file {options.file}"
    except Problem as problem:
        return str(problem)


if __name__ == "__main__":
    sys.exit(main())
