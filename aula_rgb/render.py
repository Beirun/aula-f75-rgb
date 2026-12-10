"""Turning a frame into one colour per LED."""
from openrgb.utils import RGBColor


class Renderer:
    def __init__(self, cells, led_count, mono=None, brightness=100, threshold=0):
        self.cells = cells
        self.mono = mono
        self.level = brightness
        self.threshold = threshold
        self.colors = [RGBColor(0, 0, 0) for _ in range(led_count)]

    def render(self, frame):
        """Fill and return the shared colour list for one rgb24 frame."""
        mono, level, threshold = self.mono, self.level, self.threshold
        for led, off in self.cells:
            r, g, b = frame[off], frame[off + 1], frame[off + 2]
            luma = (r * 54 + g * 183 + b * 19) >> 8
            if luma < threshold:
                r = g = b = 0
            elif mono:
                r, g, b = (mono[0] * luma // 255,
                           mono[1] * luma // 255,
                           mono[2] * luma // 255)
            self.colors[led] = RGBColor(r * level // 100,
                                        g * level // 100,
                                        b * level // 100)
        return self.colors
