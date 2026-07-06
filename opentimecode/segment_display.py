"""Afficheur 7 segments réaliste (style LED industriel)."""

from __future__ import annotations

import tkinter as tk

# Segments actifs par chiffre (a, b, c, d, e, f, g)
DIGIT_SEGMENTS: dict[str, tuple[bool, ...]] = {
    "0": (True, True, True, True, True, True, False),
    "1": (False, True, True, False, False, False, False),
    "2": (True, True, False, True, True, False, True),
    "3": (True, True, True, True, False, False, True),
    "4": (False, True, True, False, False, True, True),
    "5": (True, False, True, True, False, True, True),
    "6": (True, False, True, True, True, True, True),
    "7": (True, True, True, False, False, False, False),
    "8": (True, True, True, True, True, True, True),
    "9": (True, True, True, True, False, True, True),
}


class SegmentDisplay(tk.Canvas):
    """Canvas affichant un timecode HH:MM:SS.FF en segments LED."""

    def __init__(
        self,
        master: tk.Misc,
        digit_color: str = "#00FF00",
        bg_color: str = "#000000",
        border_color: str = "#D4A017",
        separator_color: str | None = None,
        **kwargs,
    ) -> None:
        super().__init__(
            master,
            bg=bg_color,
            highlightthickness=1,
            highlightbackground=border_color,
            highlightcolor=border_color,
            bd=0,
            **kwargs,
        )
        self._digit_color = digit_color
        self._bg_color = bg_color
        self._border_color = border_color
        self._separator_color = separator_color or digit_color
        self._text = "00:00:00.00"
        self._items: list[int] = []
        self.bind("<Configure>", self._on_resize)

    def set_colors(
        self,
        digit: str | None = None,
        background: str | None = None,
        border: str | None = None,
        separator: str | None = None,
    ) -> None:
        if digit is not None:
            self._digit_color = digit
        if background is not None:
            self._bg_color = background
            self.configure(bg=background)
        if border is not None:
            self._border_color = border
            self.configure(
                highlightbackground=border,
                highlightcolor=border,
            )
        if separator is not None:
            self._separator_color = separator
        elif digit is not None:
            self._separator_color = digit
        self._redraw()

    def set_text(self, text: str) -> None:
        if text == self._text:
            return
        self._text = text
        self._redraw()

    def _on_resize(self, _event: tk.Event | None = None) -> None:
        self._redraw()

    def _redraw(self) -> None:
        for item in self._items:
            self.delete(item)
        self._items.clear()

        w = max(self.winfo_width(), 100)
        h = max(self.winfo_height(), 40)

        chars = list(self._text)
        n_digits = sum(1 for c in chars if c.isdigit())
        n_seps = len(chars) - n_digits

        # Proportions inspirées de l'afficheur de référence
        pad_x = w * 0.04
        pad_y = h * 0.12
        usable_w = w - 2 * pad_x
        usable_h = h - 2 * pad_y

        digit_w = usable_w / (n_digits * 1.15 + n_seps * 0.35)
        sep_w = digit_w * 0.35
        gap = digit_w * 0.12

        x = pad_x
        cy = pad_y + usable_h / 2

        for ch in chars:
            if ch.isdigit():
                self._draw_digit(x, pad_y, digit_w - gap, usable_h, ch)
                x += digit_w
            elif ch in ":.":
                self._draw_separator(x + sep_w * 0.2, cy, sep_w * 0.6, ch)
                x += sep_w

    def _draw_digit(
        self, x: float, y: float, dw: float, dh: float, digit: str
    ) -> None:
        segs = DIGIT_SEGMENTS.get(digit, DIGIT_SEGMENTS["8"])
        sw = max(dw * 0.14, 3)  # épaisseur segment
        chamfer = sw * 0.45
        gap = sw * 0.35

        ix = x + gap
        iy = y + gap
        iw = dw - 2 * gap
        ih = dh - 2 * gap
        mid_y = iy + ih / 2

        horiz_len = iw - sw
        vert_len = (ih - sw * 2 - gap * 2) / 2

        segments_geom: list[tuple[bool, list[tuple[float, float]]]] = [
            # a — haut
            (
                segs[0],
                self._hex_horiz(ix + sw / 2, iy, horiz_len, sw, chamfer),
            ),
            # b — haut droite
            (
                segs[1],
                self._hex_vert(ix + iw - sw, iy + sw / 2 + gap / 2, vert_len, sw, chamfer),
            ),
            # c — bas droite
            (
                segs[2],
                self._hex_vert(
                    ix + iw - sw, mid_y + gap / 2, vert_len, sw, chamfer
                ),
            ),
            # d — bas
            (
                segs[3],
                self._hex_horiz(ix + sw / 2, iy + ih - sw, horiz_len, sw, chamfer),
            ),
            # e — bas gauche
            (
                segs[4],
                self._hex_vert(ix, mid_y + gap / 2, vert_len, sw, chamfer),
            ),
            # f — haut gauche
            (
                segs[5],
                self._hex_vert(ix, iy + sw / 2 + gap / 2, vert_len, sw, chamfer),
            ),
            # g — milieu
            (
                segs[6],
                self._hex_horiz(ix + sw / 2, mid_y - sw / 2, horiz_len, sw, chamfer),
            ),
        ]

        for active, points in segments_geom:
            if not active:
                continue
            flat = [coord for pt in points for coord in pt]
            item = self.create_polygon(
                flat,
                fill=self._digit_color,
                outline=self._digit_color,
                smooth=False,
            )
            self._items.append(item)

    def _draw_separator(
        self, x: float, cy: float, size: float, kind: str
    ) -> None:
        dot_r = max(size * 0.22, 2)
        color = self._separator_color

        if kind == ":":
            offset = size * 0.55
            for dy in (-offset, offset):
                item = self.create_polygon(
                    self._octagon(x, cy + dy, dot_r),
                    fill=color,
                    outline=color,
                )
                self._items.append(item)
        else:  # "."
            item = self.create_polygon(
                self._octagon(x, cy + size * 0.35, dot_r),
                fill=color,
                outline=color,
            )
            self._items.append(item)

    @staticmethod
    def _hex_horiz(
        x: float, y: float, length: float, thickness: float, chamfer: float
    ) -> list[tuple[float, float]]:
        t = thickness
        c = min(chamfer, length / 4, t / 2)
        return [
            (x + c, y),
            (x + length - c, y),
            (x + length, y + c),
            (x + length, y + t - c),
            (x + length - c, y + t),
            (x + c, y + t),
            (x, y + t - c),
            (x, y + c),
        ]

    @staticmethod
    def _hex_vert(
        x: float, y: float, length: float, thickness: float, chamfer: float
    ) -> list[tuple[float, float]]:
        t = thickness
        c = min(chamfer, length / 4, t / 2)
        return [
            (x + c, y),
            (x + t - c, y),
            (x + t, y + c),
            (x + t, y + length - c),
            (x + t - c, y + length),
            (x + c, y + length),
            (x, y + length - c),
            (x, y + c),
        ]

    @staticmethod
    def _octagon(cx: float, cy: float, r: float) -> list[float]:
        import math

        pts: list[float] = []
        for i in range(8):
            angle = math.pi / 4 * i - math.pi / 8
            pts.extend([cx + r * math.cos(angle), cy + r * math.sin(angle)])
        return pts


def pick_color(parent: tk.Tk, title: str, initial: str) -> str | None:
    """Boîte de dialogue couleur native tkinter."""
    from tkinter import colorchooser

    result = colorchooser.askcolor(color=initial, title=title, parent=parent)
    if result[1]:
        return result[1]
    return None
