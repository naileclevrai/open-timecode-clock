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


STOPPED_MESSAGE = "TIMECODE IS NOT RUNNING"
STOPPED_COLOR = "#FF2222"
BLINK_INTERVAL_MS = 550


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
        self._warning_item: int | None = None
        self._warning_active = False
        self._blink_visible = True
        self._blink_after_id: str | None = None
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

    def set_stopped_warning(self, active: bool) -> None:
        if active == self._warning_active:
            return
        self._warning_active = active
        if active:
            self._blink_visible = True
            self._ensure_warning_text()
            self._update_warning_visibility()
            self._schedule_blink()
        else:
            self._stop_blink()

    def _ensure_warning_text(self) -> None:
        w = max(self.winfo_width(), 100)
        h = max(self.winfo_height(), 40)
        font_size = max(int(h * 0.075), 8)
        x, y = w / 2, h - max(h * 0.1, 10)

        if self._warning_item is None:
            self._warning_item = self.create_text(
                x,
                y,
                text=STOPPED_MESSAGE,
                fill=STOPPED_COLOR,
                font=("Segoe UI", font_size, "bold"),
                anchor="center",
            )
        else:
            self.coords(self._warning_item, x, y)
            self.itemconfigure(
                self._warning_item,
                font=("Segoe UI", font_size, "bold"),
            )
        self.tag_raise(self._warning_item)

    def _update_warning_visibility(self) -> None:
        if self._warning_item is None:
            return
        self.itemconfigure(
            self._warning_item,
            state="normal" if self._blink_visible else "hidden",
        )

    def _schedule_blink(self) -> None:
        if not self._warning_active:
            return
        self._blink_visible = not self._blink_visible
        self._update_warning_visibility()
        self._blink_after_id = self.after(BLINK_INTERVAL_MS, self._schedule_blink)

    def _stop_blink(self) -> None:
        if self._blink_after_id is not None:
            self.after_cancel(self._blink_after_id)
            self._blink_after_id = None
        if self._warning_item is not None:
            self.delete(self._warning_item)
            self._warning_item = None

    def _on_resize(self, _event: tk.Event | None = None) -> None:
        self._redraw()
        if self._warning_active:
            self._ensure_warning_text()
            self._update_warning_visibility()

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
        sw = max(dw * 0.14, 3)  # segment thickness
        chamfer = sw * 0.45
        seg_gap = sw * 0.28  # uniform gap between all segments

        ix = x + seg_gap
        iy = y + seg_gap
        iw = dw - 2 * seg_gap
        ih = dh - 2 * seg_gap

        # Grid layout: a | f,b | g | e,c | d — flush corners at horizontals
        y_a = iy
        y_f = iy + sw + seg_gap
        y_g = y_f + (ih - 3 * sw - 4 * seg_gap) / 2 + seg_gap
        y_e = y_g + sw + seg_gap
        y_d = iy + ih - sw

        vh_top = y_g - seg_gap - y_f
        vh_bot = y_d - y_e  # flush with bottom bar — no corner gap

        horiz_x = ix + sw / 2
        horiz_len = iw - sw
        left_x = ix
        right_x = ix + iw - sw

        segments_geom: list[tuple[bool, list[tuple[float, float]]]] = [
            (segs[0], self._hex_horiz(horiz_x, y_a, horiz_len, sw, chamfer, flat_bottom=True)),   # a
            (segs[1], self._hex_vert(right_x, y_f, vh_top, sw, chamfer)),                          # b
            (segs[2], self._hex_vert(right_x, y_e, vh_bot, sw, chamfer, flat_bottom=True)),   # c
            (segs[3], self._hex_horiz(horiz_x, y_d, horiz_len, sw, chamfer, flat_top=True)),  # d
            (segs[4], self._hex_vert(left_x, y_e, vh_bot, sw, chamfer, flat_bottom=True)),    # e
            (segs[5], self._hex_vert(left_x, y_f, vh_top, sw, chamfer)),                          # f
            (segs[6], self._hex_horiz(horiz_x, y_g, horiz_len, sw, chamfer)),                     # g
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
        x: float,
        y: float,
        length: float,
        thickness: float,
        chamfer: float,
        flat_top: bool = False,
        flat_bottom: bool = False,
    ) -> list[tuple[float, float]]:
        t = thickness
        c = min(chamfer, length / 4, t / 2)

        if flat_top:
            # Square top edge — clean join with vertical segments above
            return [
                (x, y),
                (x + length, y),
                (x + length, y + t - c),
                (x + length - c, y + t),
                (x + c, y + t),
                (x, y + t - c),
            ]

        if flat_bottom:
            # Square bottom edge — clean join with vertical segments below
            return [
                (x + c, y),
                (x + length - c, y),
                (x + length, y + c),
                (x + length, y + t),
                (x, y + t),
                (x, y + c),
            ]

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
        x: float,
        y: float,
        length: float,
        thickness: float,
        chamfer: float,
        flat_bottom: bool = False,
        flat_top: bool = False,
    ) -> list[tuple[float, float]]:
        t = thickness
        c = min(chamfer, length / 4, t / 2)

        if flat_bottom:
            return [
                (x + c, y),
                (x + t - c, y),
                (x + t, y + c),
                (x + t, y + length),
                (x, y + length),
                (x, y + c),
            ]

        if flat_top:
            return [
                (x, y),
                (x + t, y),
                (x + t, y + length - c),
                (x + t - c, y + length),
                (x + c, y + length),
                (x, y + length - c),
            ]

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
