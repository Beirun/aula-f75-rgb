"""Command-line entry point: `play` a video on the keys or set a `solid` colour."""
import argparse

from .commands import COMMANDS


def build_parser():
    ap = argparse.ArgumentParser(prog="aula.py", description=__doc__)
    names = ",".join(command.NAME for command in COMMANDS)
    sub = ap.add_subparsers(dest="command", required=True, metavar=f"{{{names}}}")
    for command in COMMANDS:
        command.register(sub)
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    args.func(args)
