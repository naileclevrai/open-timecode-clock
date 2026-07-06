"""Application principale OpenTimecodeClock."""

from __future__ import annotations

import time
import tkinter as tk
from tkinter import messagebox, ttk

from .config import AppConfig
from .ltc_source import LtcAudioSource
from .midi_source import MidiTimecodeSource
from .segment_display import SegmentDisplay, pick_color
from .timecode import Timecode


class OpenTimecodeApp:
    APP_TITLE = "OpenTimecodeClock"
    TIMECODE_STALE_SECONDS = 1.5
    TIMECODE_CHECK_MS = 400

    def __init__(self) -> None:
        self.config = AppConfig.load()
        self.root = tk.Tk()
        self.root.title(self.APP_TITLE)
        self.root.minsize(400, 100)
        self.root.geometry(
            f"{self.config.window_width}x{self.config.window_height}"
        )
        self.root.configure(bg=self.config.colors.background)
        if self.config.always_on_top:
            self.root.attributes("-topmost", True)

        self._current_tc = Timecode()
        self._last_tc_mono: float | None = None
        self._status_text = tk.StringVar(value="Ready")
        self._fps_text = tk.StringVar(value="")

        self._midi = MidiTimecodeSource(
            on_timecode=self._on_timecode,
            on_status=self._set_status,
        )
        self._ltc = LtcAudioSource(
            on_timecode=self._on_timecode,
            on_status=self._set_status,
            sample_rate=self.config.sample_rate,
        )

        self._build_menu()
        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self._quit)
        self.root.after(300, self._auto_start)
        self.root.after(self.TIMECODE_CHECK_MS, self._check_timecode_running)

    def _build_menu(self) -> None:
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        # File
        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="Copy Timecode", command=self._copy_timecode, accelerator="Ctrl+C")
        file_menu.add_separator()
        file_menu.add_command(label="Quit", command=self._quit, accelerator="Alt+F4")
        menubar.add_cascade(label="File", menu=file_menu)

        # Edit
        edit_menu = tk.Menu(menubar, tearoff=0)
        edit_menu.add_command(label="Reset Display", command=self._reset_display)
        menubar.add_cascade(label="Edit", menu=edit_menu)

        # Input
        input_menu = tk.Menu(menubar, tearoff=0)
        self._source_var = tk.StringVar(value=self.config.source)
        input_menu.add_radiobutton(
            label="MIDI (MTC)",
            variable=self._source_var,
            value="midi",
            command=self._change_source,
        )
        input_menu.add_radiobutton(
            label="Audio (LTC)",
            variable=self._source_var,
            value="ltc",
            command=self._change_source,
        )
        input_menu.add_separator()
        input_menu.add_command(label="MIDI Port…", command=self._pick_midi_port)
        input_menu.add_command(label="Audio Device…", command=self._pick_audio_device)
        input_menu.add_separator()
        input_menu.add_command(label="Restart Capture", command=self._restart_capture)
        menubar.add_cascade(label="Input", menu=input_menu)

        # View
        view_menu = tk.Menu(menubar, tearoff=0)
        self._topmost_var = tk.BooleanVar(value=self.config.always_on_top)
        view_menu.add_checkbutton(
            label="Always on Top",
            variable=self._topmost_var,
            command=self._toggle_topmost,
        )
        view_menu.add_command(label="Fullscreen", command=self._toggle_fullscreen)
        menubar.add_cascade(label="View", menu=view_menu)

        # Settings
        settings_menu = tk.Menu(menubar, tearoff=0)
        settings_menu.add_command(label="Digit Color…", command=self._pick_digit_color)
        settings_menu.add_command(label="Background Color…", command=self._pick_bg_color)
        settings_menu.add_command(label="Border Color…", command=self._pick_border_color)
        settings_menu.add_command(label="Separator Color…", command=self._pick_sep_color)
        settings_menu.add_separator()
        settings_menu.add_command(label="Reset Colors", command=self._reset_colors)
        settings_menu.add_separator()
        settings_menu.add_command(label="Save Configuration", command=self._save_config)
        menubar.add_cascade(label="Settings", menu=settings_menu)

        # Help
        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="About", command=self._about)
        menubar.add_cascade(label="Help", menu=help_menu)

        self.root.bind("<Control-c>", lambda _e: self._copy_timecode())
        self.root.bind("<F11>", lambda _e: self._toggle_fullscreen())
        self._fullscreen = False

    def _build_ui(self) -> None:
        c = self.config.colors
        self.display = SegmentDisplay(
            self.root,
            digit_color=c.digit,
            bg_color=c.background,
            border_color=c.border,
            separator_color=c.separator_color(),
        )
        self.display.pack(fill=tk.BOTH, expand=True)
        self.display.set_text(self._current_tc.format_display())
        self.display.set_stopped_warning(True)

        status_bar = tk.Frame(self.root, bg="#1a1a1a", height=22)
        status_bar.pack(fill=tk.X, side=tk.BOTTOM)
        status_bar.pack_propagate(False)

        tk.Label(
            status_bar,
            textvariable=self._status_text,
            bg="#1a1a1a",
            fg="#888888",
            font=("Segoe UI", 9),
            anchor="w",
            padx=8,
        ).pack(side=tk.LEFT, fill=tk.X, expand=True)

        tk.Label(
            status_bar,
            textvariable=self._fps_text,
            bg="#1a1a1a",
            fg="#666666",
            font=("Segoe UI", 9),
            anchor="e",
            padx=8,
        ).pack(side=tk.RIGHT)

    def _on_timecode(self, tc: Timecode) -> None:
        self._current_tc = tc
        self._last_tc_mono = time.monotonic()
        text = tc.format_display()
        fps = tc.frame_rate.value
        self.root.after(0, lambda: self._update_display(text, fps))

    def _update_display(self, text: str, fps: float) -> None:
        self.display.set_text(text)
        self.display.set_stopped_warning(False)
        self._fps_text.set(f"{fps:g} fps")

    def _check_timecode_running(self) -> None:
        running = (
            self._last_tc_mono is not None
            and (time.monotonic() - self._last_tc_mono) < self.TIMECODE_STALE_SECONDS
        )
        self.display.set_stopped_warning(not running)
        self.root.after(self.TIMECODE_CHECK_MS, self._check_timecode_running)

    def _set_status(self, msg: str) -> None:
        self.root.after(0, lambda: self._status_text.set(msg))

    def _auto_start(self) -> None:
        self._restart_capture()

    def _stop_all(self) -> None:
        self._midi.stop()
        self._ltc.stop()

    def _restart_capture(self) -> None:
        self._stop_all()
        self._last_tc_mono = None
        self.display.set_stopped_warning(True)
        source = self._source_var.get()
        self.config.source = source
        if source == "midi":
            self._midi.start(self.config.midi_port)
        else:
            self._ltc.start(self.config.audio_device)

    def _change_source(self) -> None:
        self.config.source = self._source_var.get()
        self._restart_capture()

    def _pick_midi_port(self) -> None:
        ports = MidiTimecodeSource.list_ports()
        if not ports:
            messagebox.showwarning(
                "MIDI",
                "No MIDI port detected.\n\n"
                "Check your interface and install:\n"
                "pip install mido python-rtmidi",
                parent=self.root,
            )
            return
        current = self.config.midi_port if self.config.midi_port in ports else ports[0]
        choice = self._pick_from_list("MIDI Port", ports, current)
        if choice:
            self.config.midi_port = choice
            if self._source_var.get() == "midi":
                self._restart_capture()

    def _pick_audio_device(self) -> None:
        devices = LtcAudioSource.list_devices()
        if not devices:
            messagebox.showwarning(
                "Audio",
                "No audio input device detected.\n\n"
                "Install: pip install sounddevice",
                parent=self.root,
            )
            return
        labels = [f"[{idx}] {name}" for idx, name in devices]
        indices = [idx for idx, _ in devices]
        current_idx = self.config.audio_device
        if current_idx not in indices:
            current_idx = indices[0]
        current_label = labels[indices.index(current_idx)]

        choice = self._pick_from_list("Audio Device", labels, current_label)
        if choice:
            sel = labels.index(choice)
            self.config.audio_device = indices[sel]
            if self._source_var.get() == "ltc":
                self._restart_capture()

    def _pick_from_list(self, title: str, items: list[str], current: str) -> str | None:
        dialog = tk.Toplevel(self.root)
        dialog.title(title)
        dialog.transient(self.root)
        dialog.grab_set()
        dialog.resizable(False, False)

        tk.Label(dialog, text=title, font=("Segoe UI", 10, "bold"), padx=12, pady=8).pack()
        var = tk.StringVar(value=current)
        combo = ttk.Combobox(dialog, textvariable=var, values=items, state="readonly", width=50)
        combo.pack(padx=12, pady=4)
        combo.current(items.index(current) if current in items else 0)

        result: list[str | None] = [None]

        def ok() -> None:
            result[0] = var.get()
            dialog.destroy()

        def cancel() -> None:
            dialog.destroy()

        btn_frame = tk.Frame(dialog)
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="OK", width=10, command=ok).pack(side=tk.LEFT, padx=4)
        tk.Button(btn_frame, text="Cancel", width=10, command=cancel).pack(side=tk.LEFT, padx=4)

        dialog.wait_window()
        return result[0]

    def _pick_digit_color(self) -> None:
        color = pick_color(self.root, "Digit Color", self.config.colors.digit)
        if color:
            self.config.colors.digit = color
            self.display.set_colors(digit=color)

    def _pick_bg_color(self) -> None:
        color = pick_color(self.root, "Background Color", self.config.colors.background)
        if color:
            self.config.colors.background = color
            self.root.configure(bg=color)
            self.display.set_colors(background=color)

    def _pick_border_color(self) -> None:
        color = pick_color(self.root, "Border Color", self.config.colors.border)
        if color:
            self.config.colors.border = color
            self.display.set_colors(border=color)

    def _pick_sep_color(self) -> None:
        color = pick_color(
            self.root,
            "Separator Color",
            self.config.colors.separator_color(),
        )
        if color:
            self.config.colors.separator = color
            self.display.set_colors(separator=color)

    def _reset_colors(self) -> None:
        from .config import DisplayColors

        self.config.colors = DisplayColors()
        c = self.config.colors
        self.root.configure(bg=c.background)
        self.display.set_colors(
            digit=c.digit,
            background=c.background,
            border=c.border,
            separator=c.separator_color(),
        )

    def _reset_display(self) -> None:
        self._current_tc = Timecode()
        self._last_tc_mono = None
        self.display.set_text(self._current_tc.format_display())
        self.display.set_stopped_warning(True)
        self._fps_text.set("")

    def _toggle_topmost(self) -> None:
        val = self._topmost_var.get()
        self.config.always_on_top = val
        self.root.attributes("-topmost", val)

    def _toggle_fullscreen(self) -> None:
        self._fullscreen = not self._fullscreen
        self.root.attributes("-fullscreen", self._fullscreen)

    def _copy_timecode(self) -> None:
        text = self._current_tc.format_display()
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self._set_status(f"Copied: {text}")

    def _save_config(self) -> None:
        self.config.window_width = self.root.winfo_width()
        self.config.window_height = self.root.winfo_height()
        self.config.save()
        self._set_status("Configuration saved")

    def _about(self) -> None:
        from . import __version__

        messagebox.showinfo(
            self.APP_TITLE,
            f"OpenTimecodeClock v{__version__}\n\n"
            "Lightweight SMPTE timecode reader.\n"
            "Sources: MIDI (MTC) and audio (LTC).\n\n"
            "Python + tkinter — no heavy dependencies.",
            parent=self.root,
        )

    def _quit(self) -> None:
        self.config.window_width = max(self.root.winfo_width(), 400)
        self.config.window_height = max(self.root.winfo_height(), 100)
        self.config.save()
        self._stop_all()
        self.root.destroy()

    def run(self) -> None:
        self.root.mainloop()


def main() -> None:
    app = OpenTimecodeApp()
    app.run()


if __name__ == "__main__":
    main()
