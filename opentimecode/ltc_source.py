"""Décodeur LTC (Linear Timecode) audio en temps réel."""

from __future__ import annotations

import threading
from collections import deque
from typing import Callable

import numpy as np

from .timecode import Timecode

try:
    import sounddevice as sd
except ImportError:
    sd = None  # type: ignore[assignment]

# Mot de sync SMPTE LTC (16 bits)
SYNC_WORD = 0x3FFD  # b0011111111111101 lu MSB-first après sync

# Framerates LTC courants → bits/seconde = 80 * fps
LTC_BIT_RATES = [2000.0, 2400.0, 2401.0, 2402.0]  # 25, 30, 29.97, 30DF approx


class LtcAudioSource:
    """Capture audio et décode le signal LTC biphasé."""

    BLOCK_SIZE = 2048

    def __init__(
        self,
        on_timecode: Callable[[Timecode], None],
        on_status: Callable[[str], None] | None = None,
        sample_rate: int = 48000,
    ) -> None:
        self._on_timecode = on_timecode
        self._on_status = on_status or (lambda _m: None)
        self._sample_rate = sample_rate
        self._device: int | None = None
        self._stream = None
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()

        # Buffer d'échantillons pour le décodeur
        self._sample_buf: deque[float] = deque(maxlen=sample_rate * 2)
        self._bit_buf: deque[int] = deque(maxlen=160)
        self._samples_per_bit = sample_rate / 2400.0  # défaut 30 fps
        self._phase = 0.0
        self._last_sample = 0.0
        self._last_tc: Timecode | None = None

    @staticmethod
    def list_devices() -> list[tuple[int, str]]:
        if sd is None:
            return []
        try:
            devices = sd.query_devices()
            result = []
            for i, dev in enumerate(devices):
                if dev["max_input_channels"] > 0:
                    result.append((i, dev["name"]))
            return result
        except Exception:
            return []

    @property
    def is_running(self) -> bool:
        return self._stream is not None and self._stream.active

    def start(self, device: int | None = None) -> bool:
        self.stop()
        if sd is None:
            self._on_status("sounddevice not installed — pip install sounddevice")
            return False
        self._device = device
        self._stop.clear()
        self._sample_buf.clear()
        self._bit_buf.clear()
        self._last_tc = None

        try:
            self._stream = sd.InputStream(
                device=self._device,
                channels=1,
                samplerate=self._sample_rate,
                blocksize=self.BLOCK_SIZE,
                dtype="float32",
                callback=self._audio_callback,
            )
            self._stream.start()
            dev_name = " default"
            if device is not None:
                info = sd.query_devices(device)
                dev_name = info["name"]
            self._on_status(f"LTC audio: {dev_name} @ {self._sample_rate} Hz")
            return True
        except Exception as exc:
            self._on_status(f"Audio error: {exc}")
            return False

    def stop(self) -> None:
        self._stop.set()
        if self._stream:
            try:
                self._stream.stop()
                self._stream.close()
            except Exception:
                pass
            self._stream = None

    def _audio_callback(self, indata, _frames, _time, status) -> None:
        if status:
            pass  # xruns ignorés silencieusement
        samples = indata[:, 0]
        for s in samples:
            self._sample_buf.append(float(s))
        self._decode_available()

    def _decode_available(self) -> None:
        """Extraction de bits par détection de transitions (bi-phase mark)."""
        min_samples = int(self._samples_per_bit * 0.5)
        while len(self._sample_buf) >= min_samples * 2:
            bit = self._extract_next_bit()
            if bit is None:
                break
            self._bit_buf.append(bit)
            if len(self._bit_buf) >= 80:
                self._try_parse_frame()

    def _extract_next_bit(self) -> int | None:
        """Décode un bit bi-phase mark depuis le buffer d'échantillons."""
        spb = self._samples_per_bit
        window = int(spb)
        if len(self._sample_buf) < window:
            return None

        chunk = [self._sample_buf.popleft() for _ in range(window)]

        # Compter les transitions (zero-crossings avec hysteresis)
        threshold = 0.05
        transitions = 0
        prev_sign = chunk[0] > threshold
        for s in chunk[1:]:
            sign = s > threshold
            if sign != prev_sign and abs(s) > threshold:
                transitions += 1
                prev_sign = sign

        # BPM : 0 = 1 transition, 1 = 2 transitions par cellule
        return 1 if transitions >= 2 else 0

    def _try_parse_frame(self) -> None:
        bits = list(self._bit_buf)
        # Recherche du mot de sync sur les 16 premiers bits glissants
        for offset in range(min(16, len(bits) - 79)):
            word_bits = bits[offset : offset + 80]
            if not self._check_sync(word_bits[:16]):
                continue
            tc = self._parse_timecode(word_bits)
            if tc and (self._last_tc is None or tc.format_display() != self._last_tc.format_display()):
                self._last_tc = tc
                self._on_timecode(tc)
            # Consommer les bits décodés
            for _ in range(offset + 80):
                if self._bit_buf:
                    self._bit_buf.popleft()
            return

        # Pas de sync : avancer d'un bit
        if self._bit_buf:
            self._bit_buf.popleft()

    @staticmethod
    def _check_sync(first_16: list[int]) -> bool:
        val = 0
        for b in first_16:
            val = (val << 1) | b
        return val == SYNC_WORD

    @staticmethod
    def _parse_timecode(bits: list[int]) -> Timecode | None:
        if len(bits) < 80:
            return None

        # Layout SMPTE LTC (bits 0-15 = sync, puis données BCD)
        frames_units = sum(bits[16 + i] << i for i in range(4))
        frames_tens = sum(bits[20 + i] << i for i in range(2))
        frames = frames_tens * 10 + frames_units

        seconds_units = sum(bits[24 + i] << i for i in range(4))
        seconds_tens = sum(bits[28 + i] << i for i in range(3))
        seconds = seconds_tens * 10 + seconds_units

        minutes_units = sum(bits[32 + i] << i for i in range(4))
        minutes_tens = sum(bits[36 + i] << i for i in range(3))
        minutes = minutes_tens * 10 + minutes_units

        hours_units = sum(bits[40 + i] << i for i in range(4))
        hours_tens = sum(bits[44 + i] << i for i in range(2))
        hours = hours_tens * 10 + hours_units

        drop_frame = bool(bits[10]) if len(bits) > 10 else False
        color_frame = bool(bits[11]) if len(bits) > 11 else False

        return Timecode.from_ltc_bcd(
            hours, minutes, seconds, frames, drop_frame, color_frame
        ).normalize()
