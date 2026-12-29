"""Reads recipes from a JSON file and puts them into Mealie, with every ingredient split into amount, unit and food."""


class Problem(Exception):
    """Something to tell the user in plain words."""
