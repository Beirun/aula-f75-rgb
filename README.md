# aula-f75-rgb

Lighting scripts for the AULA F75 keyboard, driven through OpenRGB's SDK server. They run on Linux and Windows. RGB only works over the USB cable (`258a:010c`); over Bluetooth the board exposes no vendor interface.

The Windows path is untested: I wrote it without a Windows machine, so expect to debug the first run.

## Setup

You need OpenRGB 1.0 or newer, ffmpeg, Python 3.9+ and the Python SDK client.

**Linux (Arch)**

```
sudo pacman -S openrgb ffmpeg
yay -S python-openrgb
```

The openrgb package ships the F75 driver and the udev rule, so after a `udevadm trigger` the keyboard shows up as `AULA F75`.

**Windows**

1. Install OpenRGB from openrgb.org and ffmpeg (for example `winget install Gyan.FFmpeg`), with ffmpeg on `PATH`.
2. `py -m pip install -r requirements.txt`
3. Tell the scripts where OpenRGB lives, either by adding its folder to `PATH` or by setting `OPENRGB_PATH` to the full path of `OpenRGB.exe`. They use it to start OpenRGB when it isn't already running.

The firmware falls back to its own cycling effect when colour writes stop, so OpenRGB has to keep running. It also has to run with `--server`, or the SDK port is closed and clients fail. The scripts start it that way if they can find it.

## Scripts

Everything goes through one entry point, `aula.py`, with two subcommands. On Windows use `py aula.py` instead of `python aula.py`.

`aula.py solid [RRGGBB]` sets every key to one colour (default `7AA2F7`, or `$AULA_RGB_COLOR`) and leaves OpenRGB running to hold it. Run it at login.

- **Linux (Hyprland):** run `python3 /path/to/aula.py solid` from the start hook, for example `hl.exec_cmd("python3 $HOME/Projects/aula-f75-rgb/aula.py solid")` in a Lua config.
- **Windows:** put a shortcut to `pythonw.exe aula.py solid` in the Startup folder (`shell:startup`). `pythonw` avoids a console window.

`aula.py play` plays any video, GIF or URL that ffmpeg can open on the keys:

```
python aula.py play clip.mp4
python aula.py play clip.gif --loop --fit cover
python aula.py play bad-apple.mp4 --mono --start 0:32 --duration 10
python aula.py play clip.mp4 --mono 7AA2F7 --brightness 60 --fps 20
```

Each frame is scaled to 14x6 and the keys sample it row by row. The Del/End/arrow cluster mirrors the rightmost cell. Playback is paced to `--fps`, and the keyboard goes back to a solid colour when it ends.

| Option | Effect |
|---|---|
| `--fps N` | Frame rate, default 12 |
| `--start T`, `--duration S` | Play a slice, e.g. `--start 0:32 --duration 10` |
| `--loop` | Repeat until Ctrl+C |
| `--fit stretch\|cover\|contain` | `stretch` fills the grid, `cover` crops to keep the aspect ratio, `contain` letterboxes |
| `--mono [RRGGBB]` | Brightness only, white or tinted; good for black-and-white video |
| `--brightness 0-100` | Scale the output |
| `--threshold 0-255` | Pixels dimmer than this stay dark |
| `--restore RRGGBB` | Colour to set at the end (default `$AULA_RGB_COLOR` or `7AA2F7`) |

The default is full colour. Black-and-white video such as Bad Apple looks the same in either mode.

## Environment

| Variable | Effect |
|---|---|
| `AULA_RGB_COLOR` | Resting colour for `solid` and `play --restore` |
| `OPENRGB_PATH` | Full path to the OpenRGB executable, used when it has to be started |

## Layout

`aula.py` is a thin entry point. The code is in `aula_rgb/`:

| File | Job |
|---|---|
| `layout.py` | Key grid and the key-to-cell mapping; no OpenRGB dependency |
| `device.py` | Finds and starts OpenRGB, connects, waits for the keyboard to be detected |
| `video.py` | Builds the ffmpeg command and yields 14x6 rgb24 frames |
| `render.py` | Turns a frame into one colour per LED (colour, mono, brightness, threshold) |
| `player.py` | The paced send loop and the colour restore |
| `color.py` | `RRGGBB` parsing and the default colour |
| `cli.py` | Builds the parser from the command list and dispatches |
| `commands/` | One module per subcommand (`play.py`, `solid.py`), each with `NAME`, `register(sub)` and `run(args)`. To add a command, create a module and list it in `commands/__init__.py` |

## Notes

- OpenRGB lists the keyboard twice (same `hidraw3` on Linux). The scripts use the first entry.
- Right after OpenRGB starts, its port opens before hardware detection finishes, so the scripts wait up to 30 seconds for the keyboard when they launched OpenRGB themselves, and 3 seconds when it was already running.
- OpenRGB does not rescan USB after a hot-plug. An instance that started while the keyboard was unplugged or on Bluetooth never sees it, and one that was running during a replug keeps writing to the old, deleted `/dev/hidrawN`, which fails silently. On Linux `aula.py` catches both (the keyboard is on the USB bus but unlisted, or OpenRGB holds a deleted hidraw device), restarts OpenRGB once and looks again. On Windows it can't check either, so restart OpenRGB yourself if the keyboard is reported as not found or the keys stop responding after a replug.
- Six rows by 14 columns is all the resolution there is, so high-contrast video with large shapes reads best.
