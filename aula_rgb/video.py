"""Decoding any ffmpeg input into rgb24 frames at the keyboard's resolution."""
import subprocess
from contextlib import contextmanager

from .layout import HEIGHT, WIDTH

FRAME_SIZE = WIDTH * HEIGHT * 3
SUPERSAMPLE = 8


def video_filter(fps, fit):
    big_w, big_h = WIDTH * SUPERSAMPLE, HEIGHT * SUPERSAMPLE
    if fit == "cover":
        pre = (f"scale={big_w}:{big_h}:force_original_aspect_ratio=increase,"
               f"crop={big_w}:{big_h},")
    elif fit == "contain":
        pre = (f"scale={big_w}:{big_h}:force_original_aspect_ratio=decrease,"
               f"pad={big_w}:{big_h}:(ow-iw)/2:(oh-ih)/2,")
    else:
        pre = ""
    return f"fps={fps},{pre}scale={WIDTH}:{HEIGHT}:flags=area"


def ffmpeg_command(source, fps, fit="stretch", start=None, duration=None, loop=False):
    cmd = ["ffmpeg", "-v", "error", "-nostdin"]
    if loop:
        cmd += ["-stream_loop", "-1"]
    if start:
        cmd += ["-ss", start]
    cmd += ["-i", source]
    if duration:
        cmd += ["-t", str(duration)]
    cmd += ["-vf", video_filter(fps, fit), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    return cmd


def read_frames(proc):
    while True:
        buf = proc.stdout.read(FRAME_SIZE)
        if len(buf) < FRAME_SIZE:
            return
        yield buf


@contextmanager
def stream_frames(source, fps, **options):
    """Yield an iterator of frames and make sure ffmpeg is stopped afterwards."""
    proc = subprocess.Popen(ffmpeg_command(source, fps, **options),
                            stdout=subprocess.PIPE)
    try:
        yield read_frames(proc)
    finally:
        proc.terminate()
