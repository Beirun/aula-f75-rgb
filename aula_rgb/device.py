"""Connecting to the OpenRGB SDK server and finding the keyboard."""
import os
import shutil
import subprocess
import time

from openrgb import OpenRGBClient

DEVICE = "AULA F75"

# Windows process-creation flags: DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP.
_WINDOWS_DETACH = 0x00000008 | 0x00000200


def find_openrgb():
    """Path to the OpenRGB executable, or None. $OPENRGB_PATH wins."""
    configured = os.environ.get("OPENRGB_PATH")
    if configured:
        return configured
    for name in ("openrgb", "OpenRGB"):
        found = shutil.which(name)
        if found:
            return found
    return None


def detach_kwargs(windows=os.name == "nt"):
    """Popen options that keep OpenRGB alive when our console gets Ctrl+C."""
    if windows:
        return {"creationflags": _WINDOWS_DETACH}
    return {"start_new_session": True}


def start_openrgb():
    exe = find_openrgb()
    if not exe:
        return False
    try:
        subprocess.Popen([exe, "--startminimized", "--server"],
                         stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL, **detach_kwargs())
    except OSError:
        return False
    return True


def connect(timeout=20.0):
    """Connect to the SDK server, starting OpenRGB if nothing is listening.

    Returns (client, started) where started says whether we launched OpenRGB.
    """
    spawned = False
    deadline = time.monotonic() + timeout
    while True:
        try:
            return OpenRGBClient(name="aula-play"), spawned
        except OSError:
            if time.monotonic() > deadline:
                raise SystemExit("OpenRGB SDK not reachable on 127.0.0.1:6742")
            if not spawned:
                if not start_openrgb():
                    raise SystemExit(
                        "OpenRGB is not running with --server, and its executable "
                        "could not be started. Start it yourself with `--server`, "
                        "or set OPENRGB_PATH to the executable.")
                spawned = True
            time.sleep(1)


def find_device(client, wait=0.0):
    """Return the keyboard, polling for up to `wait` seconds.

    The SDK port opens before OpenRGB finishes detecting hardware, so right
    after a cold start the device list is empty for a few seconds.
    """
    deadline = time.monotonic() + wait
    while True:
        for dev in client.devices:
            if dev.name == DEVICE:
                return dev
        if time.monotonic() >= deadline:
            raise SystemExit(
                f"{DEVICE} not found. RGB needs the USB cable. If you plugged it in "
                "after OpenRGB started, restart OpenRGB: it does not rescan USB.")
        time.sleep(1)
        client.update()


def open_keyboard(started_wait=30.0, running_wait=3.0):
    """Connect and return the keyboard, waiting longer if we just started OpenRGB."""
    client, started = connect()
    return find_device(client, started_wait if started else running_wait)


def led_names(dev):
    return [led.name.removeprefix("Key: ") for led in dev.leds]
