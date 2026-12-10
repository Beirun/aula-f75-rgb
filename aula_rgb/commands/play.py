"""The `play` subcommand: stream a video onto the keys."""
import argparse
import os
import shutil

from .. import player
from ..color import default_color_text, hex_color
from ..device import led_names, open_keyboard
from ..layout import build_cells
from ..render import Renderer
from ..video import stream_frames

NAME = "play"

DESCRIPTION = """\
ffmpeg scales each frame to 14x6, every key samples the cell at its row and
column, and each frame goes out as one colour list over the SDK server.
Anything ffmpeg can read works as the input.
"""


def register(sub):
    p = sub.add_parser(NAME, help="play a video, GIF or URL on the keys",
                       description=DESCRIPTION,
                       formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("video", help="video, GIF or URL that ffmpeg can open")
    p.add_argument("--fps", type=float, default=12)
    p.add_argument("--start", help="start timestamp, e.g. 0:32")
    p.add_argument("--duration", help="seconds to play")
    p.add_argument("--loop", action="store_true", help="repeat until Ctrl+C")
    p.add_argument("--fit", choices=["stretch", "cover", "contain"], default="stretch",
                   help="stretch fills the grid (default), cover crops to keep the "
                        "aspect ratio, contain letterboxes")
    p.add_argument("--mono", nargs="?", const="FFFFFF", type=hex_color, metavar="RRGGBB",
                   help="play brightness only, tinted white or the given colour "
                        "(default: full colour)")
    p.add_argument("--brightness", type=int, default=100, metavar="0-100",
                   help="scale the output (default 100)")
    p.add_argument("--threshold", type=int, default=0, metavar="0-255",
                   help="pixels with luma below this stay dark (default 0)")
    p.add_argument("--restore", type=hex_color, default=default_color_text(),
                   metavar="RRGGBB",
                   help="solid colour to set when playback ends "
                        "(default $AULA_RGB_COLOR or 7AA2F7)")
    p.set_defaults(func=run)


def run(args):
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg not found")
    if "://" not in args.video and not os.path.exists(args.video):
        raise SystemExit(f"No such file: {args.video}")
    if not 0 <= args.brightness <= 100:
        raise SystemExit("--brightness must be 0-100")

    dev = open_keyboard()
    dev.set_custom_mode()

    cells = build_cells(led_names(dev))
    if not cells:
        raise SystemExit("none of the expected keys matched the device LED list")

    renderer = Renderer(cells, len(dev.leds), mono=args.mono,
                        brightness=args.brightness, threshold=args.threshold)
    with stream_frames(args.video, args.fps, fit=args.fit, start=args.start,
                       duration=args.duration, loop=args.loop) as frames:
        sent, spent = player.play(dev, frames, renderer, args.fps, args.restore)
    if sent:
        print(f"{sent} frames, {spent / sent * 1000:.1f} ms per update")
