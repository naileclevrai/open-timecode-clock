"""Lecture MIDI Time Code (MTC quarter-frame + SysEx)."""

from __future__ import annotations

import threading
import time
from typing import Callable

from .timecode import FrameRate, Timecode

try:
    import mido
except ImportError:
    mido = None  # type: ignore[assignment]


class MidiTimecodeSource:
    """Thread dédié lisant le MTC depuis un port MIDI."""

    def __init__(
        self,
        on_timecode: Callable[[Timecode], None],
        on_status: Callable[[str], None] | None = None,
    ) -> None:
        self._on_timecode = on_timecode
        self._on_status = on_status or (lambda _m: None)
        self._port_name = ""
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._port = None

        # État quarter-frame
        self._qf_buffer: dict[int, int] = {}
        self._last_qf_time = 0.0
        self._frame_rate = FrameRate.FPS_25

    @staticmethod
    def list_ports() -> list[str]:
        if mido is None:
            return []
        try:
            return mido.get_input_names()
        except Exception:
            return []

    @property
    def is_running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self, port_name: str) -> bool:
        self.stop()
        if mido is None:
            self._on_status("mido not installed — pip install mido python-rtmidi")
            return False
        names = self.list_ports()
        if not names:
            self._on_status("No MIDI port detected")
            return False
        if port_name and port_name in names:
            chosen = port_name
        else:
            chosen = names[0]
        self._port_name = chosen
        self._stop.clear()
        self._qf_buffer.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        return True

    def stop(self) -> None:
        self._stop.set()
        if self._port:
            try:
                self._port.close()
            except Exception:
                pass
            self._port = None
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.5)
        self._thread = None

    def _run(self) -> None:
        try:
            self._port = mido.open_input(self._port_name)
            self._on_status(f"MIDI : {self._port_name}")
        except Exception as exc:
            self._on_status(f"MIDI error: {exc}")
            return

        try:
            for msg in self._port:
                if self._stop.is_set():
                    break
                self._handle_message(msg)
        except Exception as exc:
            self._on_status(f"MIDI disconnected: {exc}")
        finally:
            if self._port:
                try:
                    self._port.close()
                except Exception:
                    pass
                self._port = None

    def _handle_message(self, msg) -> None:
        if msg.type == "quarter_frame":
            self._handle_quarter_frame(msg.frame_type, msg.frame_value)
        elif msg.type == "sysex":
            self._handle_sysex(bytes(msg.data))

    def _handle_quarter_frame(self, frame_type: int, value: int) -> None:
        now = time.monotonic()
        # Nouvelle séquence si gap > 50 ms
        if now - self._last_qf_time > 0.05:
            self._qf_buffer.clear()
        self._last_qf_time = now

        self._qf_buffer[frame_type] = value

        if frame_type == 7:
            self._frame_rate = FrameRate.from_mtc(value)

        if len(self._qf_buffer) == 8:
            tc = self._assemble_quarter_frames()
            if tc:
                self._on_timecode(tc)
            self._qf_buffer.clear()

    def _assemble_quarter_frames(self) -> Timecode | None:
        try:
            q = self._qf_buffer
            frames = ((q.get(1, 0) & 0x03) << 4) | (q.get(0, 0) & 0x0F)
            seconds = ((q.get(3, 0) & 0x03) << 4) | (q.get(2, 0) & 0x0F)
            minutes = ((q.get(5, 0) & 0x03) << 4) | (q.get(4, 0) & 0x0F)
            hours = (((q.get(7, 0) >> 1) & 0x01) << 4) | (q.get(6, 0) & 0x0F)
            return Timecode(
                hours=hours,
                minutes=minutes,
                seconds=seconds,
                frames=frames,
                frame_rate=self._frame_rate,
            ).normalize()
        except (KeyError, ValueError):
            return None

    def _handle_sysex(self, data: bytes) -> None:
        # MTC full message : F0 7F 7F 01 01 hr mn sc fr ff F7
        if len(data) < 5:
            return
        if data[0:4] != bytes([0x7F, 0x7F, 0x01, 0x01]):
            return
        if len(data) < 9:
            return
        hr, mn, sc, fr, ff = data[4:9]
        rate = FrameRate.from_mtc((hr >> 5) & 0x03)
        tc = Timecode(
            hours=hr & 0x1F,
            minutes=mn & 0x3F,
            seconds=sc & 0x3F,
            frames=fr & 0x1F,
            frame_rate=rate,
        ).normalize()
        self._on_timecode(tc)
