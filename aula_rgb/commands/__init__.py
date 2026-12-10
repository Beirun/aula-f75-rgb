"""Subcommands. A command module defines NAME, register(sub) and run(args).

To add one, create the module and list it here.
"""
from . import play, solid

COMMANDS = [play, solid]
