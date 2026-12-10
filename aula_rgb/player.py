"""The paced playback loop."""
import time

from openrgb.utils import RGBColor


def play(dev, frames, renderer, fps, restore):
    """Send frames to the keyboard at `fps`, then set a solid colour.

    Returns (frames_sent, seconds_spent_rendering_and_sending).
    """
    sent = 0
    spent = 0.0
    start = time.monotonic()
    try:
        for frame in frames:
            t0 = time.monotonic()
            dev.set_colors(renderer.render(frame), fast=True)
            spent += time.monotonic() - t0
            sent += 1
            delay = start + sent / fps - time.monotonic()
            if delay > 0:
                time.sleep(delay)
    except KeyboardInterrupt:
        pass
    finally:
        dev.set_colors([RGBColor(*restore) for _ in dev.leds], fast=True)
    return sent, spent
