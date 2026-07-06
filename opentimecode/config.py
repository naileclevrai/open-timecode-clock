"""Configuration persistante de l'application."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

CONFIG_PATH = Path.home() / ".opentimecodeclock.json"


@dataclass
class DisplayColors:
    background: str = "#000000"
    digit: str = "#00FF00"
    border: str = "#D4A017"
    separator: str = ""  # vide = même couleur que digit

    def separator_color(self) -> str:
        return self.separator or self.digit


@dataclass
class AppConfig:
    source: str = "midi"  # "midi" | "ltc"
    midi_port: str = ""
    audio_device: int | None = None
    sample_rate: int = 48000
    frame_rate_hint: str = "auto"  # auto | 24 | 25 | 29.97 | 30
    always_on_top: bool = False
    window_width: int = 720
    window_height: int = 160
    colors: DisplayColors = field(default_factory=DisplayColors)

    def save(self) -> None:
        data = asdict(self)
        CONFIG_PATH.write_text(json.dumps(data, indent=2), encoding="utf-8")

    @classmethod
    def load(cls) -> AppConfig:
        if not CONFIG_PATH.exists():
            return cls()
        try:
            data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            colors = DisplayColors(**data.pop("colors", {}))
            return cls(colors=colors, **data)
        except (json.JSONDecodeError, TypeError, KeyError):
            return cls()
