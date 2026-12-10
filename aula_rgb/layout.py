"""Where each key sits on the 14x6 video grid."""

WIDTH = 14
HEIGHT = 6

ROWS = [
    ["Escape"] + [f"F{i}" for i in range(1, 13)],
    ["`"] + [str(i) for i in range(1, 10)] + ["0", "-", "=", "Backspace"],
    ["Tab", "Q", "W", "E", "R", "T", "Y", "U", "I", "O", "P", "[", "]", "\\ (ANSI)"],
    ["Caps Lock", "A", "S", "D", "F", "G", "H", "J", "K", "L", ";", "", "Enter"],
    ["Left Shift", "Z", "X", "C", "V", "B", "N", "M", ",", ".", "/", "Right Shift"],
    ["Left Control", "Left Windows", "Left Alt", "Space", "Right Fn", "Right Control"],
]

# Keys outside the main block, mapped to the grid row they share.
CLUSTER = {
    "Delete": 1, "Page Up": 2, "Page Down": 3,
    "Up Arrow": 4, "End": 4,
    "Left Arrow": 5, "Down Arrow": 5, "Right Arrow": 5,
}


def build_cells(led_names):
    """Return (led_index, byte_offset) pairs for an rgb24 frame of WIDTH x HEIGHT.

    Each row is stretched across the grid, so a short row samples every other
    column. The cluster keys all sample the rightmost column.
    """
    pos = {}
    for i, name in enumerate(led_names):
        pos.setdefault(name, i)
    cells = []
    for row_idx, row in enumerate(ROWS):
        for j, name in enumerate(row):
            if name not in pos:
                continue
            x = round(j * (WIDTH - 1) / (len(row) - 1))
            cells.append((pos[name], (row_idx * WIDTH + x) * 3))
    for name, row_idx in CLUSTER.items():
        if name in pos:
            cells.append((pos[name], (row_idx * WIDTH + WIDTH - 1) * 3))
    return cells
