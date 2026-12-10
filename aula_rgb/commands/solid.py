"""The `solid` subcommand: one colour on every key."""
import argparse

from openrgb.utils import RGBColor

from ..color import default_color_text, hex_color
from ..device import open_keyboard

NAME = "solid"

DESCRIPTION = """\
Set every key to one colour and leave OpenRGB running to hold it. The AULA F75
firmware falls back to its own cycling effect when colour writes stop, and
OpenRGB resends the colour once a second.
"""


def register(sub):
    s = sub.add_parser(NAME, help="set every key to one colour",
                       description=DESCRIPTION,
                       formatter_class=argparse.RawDescriptionHelpFormatter)
    s.add_argument("color", nargs="?", type=hex_color, default=default_color_text(),
                   metavar="RRGGBB", help="default $AULA_RGB_COLOR or 7AA2F7")
    s.set_defaults(func=run)


def run(args):
    dev = open_keyboard()
    dev.set_custom_mode()
    dev.set_color(RGBColor(*args.color))
