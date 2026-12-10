"""Colour parsing shared by the entry points."""
import argparse
import os

DEFAULT_COLOR = "7AA2F7"


def hex_color(text):
    try:
        if len(text) != 6:
            raise ValueError
        return tuple(int(text[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected RRGGBB, got {text!r}")


def default_color_text():
    """The resting colour as RRGGBB text, so argparse validates it like user input."""
    return os.environ.get("AULA_RGB_COLOR", DEFAULT_COLOR)
