"""Utilitaires SMPTE timecode."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class FrameRate(Enum):
    FPS_24 = 24.0
    FPS_25 = 25.0
    FPS_2997_DF = 29.97  # drop-frame
    FPS_30 = 30.0

    @classmethod
    def from_mtc(cls, code: int) -> FrameRate:
        mapping = {0: cls.FPS_24, 1: cls.FPS_25, 2: cls.FPS_2997_DF, 3: cls.FPS_30}
        return mapping.get(code & 0x03, cls.FPS_25)

    @property
    def max_frames(self) -> int:
        if self == FrameRate.FPS_24:
            return 24
        if self == FrameRate.FPS_25:
            return 25
        return 30


@dataclass
class Timecode:
    hours: int = 0
    minutes: int = 0
    seconds: int = 0
    frames: int = 0
    frame_rate: FrameRate = FrameRate.FPS_25

    def normalize(self) -> Timecode:
        max_f = self.frame_rate.max_frames
        if self.frames >= max_f:
            carry, self.frames = divmod(self.frames, max_f)
            self.seconds += carry
        if self.seconds >= 60:
            carry, self.seconds = divmod(self.seconds, 60)
            self.minutes += carry
        if self.minutes >= 60:
            carry, self.minutes = divmod(self.minutes, 60)
            self.hours = (self.hours + carry) % 24
        return self

    def format_display(self, separator_frames: str = ".") -> str:
        """Format HH:MM:SS.FF (comme l'afficheur LED de référence)."""
        return (
            f"{self.hours:02d}:{self.minutes:02d}:{self.seconds:02d}"
            f"{separator_frames}{self.frames:02d}"
        )

    def copy(self) -> Timecode:
        return Timecode(
            self.hours, self.minutes, self.seconds, self.frames, self.frame_rate
        )

    @classmethod
    def from_ltc_bcd(
        cls,
        hours: int,
        minutes: int,
        seconds: int,
        frames: int,
        drop_frame: bool,
        color_frame: bool,
    ) -> Timecode:
        rate = FrameRate.FPS_2997_DF if drop_frame else (
            FrameRate.FPS_30 if color_frame else FrameRate.FPS_25
        )
        return cls(hours, minutes, seconds, frames, rate).normalize()
