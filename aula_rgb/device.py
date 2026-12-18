"""Connecting to the OpenRGB SDK server and finding the keyboard."""
import os
import shutil
import socket
import subprocess
import sys
import time

from openrgb import OpenRGBClient

DEVICE = "AULA F75"
KEYBOARD_USB_ID = ("258a", "010c")
SDK_PORT = 6742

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
    """Return the keyboard, or None if it is not listed after `wait` seconds.

    The SDK port opens before OpenRGB finishes detecting hardware, so right
    after a cold start the device list is empty for a few seconds.
    """
    deadline = time.monotonic() + wait
    while True:
        for dev in client.devices:
            if dev.name == DEVICE:
                return dev
        if time.monotonic() >= deadline:
            return None
        time.sleep(1)
        client.update()


def keyboard_on_usb():
    """Whether the keyboard is on the USB bus: True or False on Linux, None elsewhere."""
    base = "/sys/bus/usb/devices"
    if not os.path.isdir(base):
        return None
    for entry in os.listdir(base):
        try:
            with open(f"{base}/{entry}/idVendor") as vendor, \
                    open(f"{base}/{entry}/idProduct") as product:
                if (vendor.read().strip(), product.read().strip()) == KEYBOARD_USB_ID:
                    return True
        except OSError:
            continue
    return False


def holds_dead_hidraw(proc="/proc"):
    """Whether a running OpenRGB has a hidraw device open that was unplugged.

    After a replug the kernel hands the keyboard a new /dev/hidrawN, but OpenRGB
    keeps writing to the old node, and those writes fail without any error.
    Linux only: reads /proc, so it returns False where that doesn't exist.
    """
    try:
        entries = os.listdir(proc)
    except OSError:
        return False
    for pid in entries:
        if not pid.isdigit():
            continue
        try:
            with open(f"{proc}/{pid}/comm") as f:
                if f.read().strip() != "openrgb":
                    continue
            for fd in os.listdir(f"{proc}/{pid}/fd"):
                target = os.readlink(f"{proc}/{pid}/fd/{fd}")
                if target.startswith("/dev/hidraw") and target.endswith(" (deleted)"):
                    return True
        except OSError:
            continue
    return False


def stop_openrgb(timeout=5.0):
    """Kill OpenRGB and wait for its SDK port to close. True once it is gone."""
    if os.name == "nt":
        cmd = ["taskkill", "/F", "/IM", "OpenRGB.exe"]
    else:
        cmd = ["pkill", "-x", "openrgb"]
    try:
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return False
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            socket.create_connection(("127.0.0.1", SDK_PORT), timeout=0.5).close()
        except OSError:
            return True
        time.sleep(0.2)
    return False


def open_keyboard(started_wait=30.0, running_wait=3.0):
    """Connect and return the keyboard, waiting longer if we just started OpenRGB.

    OpenRGB never rescans USB, so an instance that started while the keyboard
    was unplugged or on Bluetooth stays blind to it, and one that was running
    when the keyboard was replugged writes to a dead handle. In either case
    restart OpenRGB once and look again.
    """
    client, started = connect()
    dev = find_device(client, started_wait if started else running_wait)
    restarted = False
    stale = keyboard_on_usb() if dev is None else holds_dead_hidraw()
    if stale and not started and stop_openrgb():
        print("OpenRGB lost track of the keyboard (started before it was on USB, "
              "or it was replugged); restarting it.", file=sys.stderr)
        client, _ = connect()
        dev = find_device(client, started_wait)
        restarted = True
    if dev is None:
        if restarted:
            raise SystemExit(
                f"OpenRGB was restarted but still does not list {DEVICE}. Check that "
                "its udev rules are installed and that you can open the keyboard's "
                "hidraw device.")
        raise SystemExit(
            f"{DEVICE} not found. RGB needs the USB cable. If you plugged it in "
            "after OpenRGB started, restart OpenRGB: it does not rescan USB.")
    return dev


def led_names(dev):
    return [led.name.removeprefix("Key: ") for led in dev.leds]
