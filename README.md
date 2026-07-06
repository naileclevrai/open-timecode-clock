<div align="center">

# ⏱️ Open Timecode Clock

**Lightweight · Reliable · Cross-platform SMPTE timecode reader**

A minimal Python app that reads **MIDI MTC** or **audio LTC** and displays live timecode on a realistic **7-segment LED** clock — just like a broadcast decoder.

<br>

[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)
[![Platform](https://img.shields.io/badge/Platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey?style=for-the-badge)](https://github.com/naileclevrai/open-timecode-clock)

<br>

```
┌──────────────────────────────────────┐
│         00:00:14.83                  │
│    ▄▄▄  ▄▄▄  ▄▄▄  · ▄▄                │
│   classic 7-segment LED display      │
└──────────────────────────────────────┘
```

<br>

[🚀 Quick Start](#-quick-start) ·
[📦 Modules](#-modules) ·
[🎛️ Usage](#️-usage) ·
[⚙️ Configuration](#️-configuration) ·
[💡 Tips](#-tips)

</div>

---

## ✨ Features

| | |
|:---:|:---|
| 🎹 | **MIDI MTC** — quarter-frame + SysEx (recommended, most reliable) |
| 🔊 | **Audio LTC** — real-time Linear Timecode decoding from line input |
| 🖥️ | **7-segment display** — industrial LED look with chamfered segments |
| 🎨 | **Configurable colors** — digits, background, border, separators |
| 📋 | **Windows-style menu bar** — File, Edit, Input, View, Settings, Help |
| 💾 | **Persistent settings** — saved to `~/.opentimecodeclock.json` |
| 🪶 | **Lightweight** — tkinter GUI, no Electron, no Qt |

---

## 🚀 Quick Start

```bash
git clone https://github.com/naileclevrai/open-timecode-clock.git
cd open-timecode-clock
pip install -r requirements.txt
python main.py
```

<details>
<summary><b>📥 Dependencies</b></summary>

<br>

| Package | Purpose |
|---------|---------|
| [mido](https://mido.readthedocs.io/) | MIDI message parsing |
| [python-rtmidi](https://github.com/SpotlightKid/python-rtmidi) | Real-time MIDI I/O |
| [sounddevice](https://python-sounddevice.readthedocs.io/) | Audio capture (PortAudio) |
| [numpy](https://numpy.org/) | LTC signal processing |
| **tkinter** | GUI *(bundled with Python)* |

</details>

---

## 📦 Modules

<div align="center">

| Module | Description | Link |
|:------:|:------------|:----:|
| 🚀 `main.py` | Application entry point | [View](https://github.com/naileclevrai/open-timecode-clock/blob/main/main.py) |
| 🖼️ `app.py` | Main window, menu bar & UI logic | [View](https://github.com/naileclevrai/open-timecode-clock/blob/main/opentimecode/app.py) |
| 🔢 `segment_display.py` | Canvas-based 7-segment LED renderer | [View](https://github.com/naileclevrai/open-timecode-clock/blob/main/opentimecode/segment_display.py) |
| 🎹 `midi_source.py` | MIDI Time Code (MTC) reader thread | [View](https://github.com/naileclevrai/open-timecode-clock/blob/main/opentimecode/midi_source.py) |
| 🔊 `ltc_source.py` | LTC audio capture & bi-phase decoder | [View](https://github.com/naileclevrai/open-timecode-clock/blob/main/opentimecode/ltc_source.py) |
| ⏰ `timecode.py` | SMPTE timecode data model & formatting | [View](https://github.com/naileclevrai/open-timecode-clock/blob/main/opentimecode/timecode.py) |
| ⚙️ `config.py` | Settings persistence (JSON) | [View](https://github.com/naileclevrai/open-timecode-clock/blob/main/opentimecode/config.py) |

</div>

<br>

```
open-timecode-clock/
├── main.py                      🚀 Entry point
├── requirements.txt             📋 Dependencies
└── opentimecode/
    ├── app.py                   🖼️  GUI & menus
    ├── segment_display.py       🔢 7-segment LED
    ├── midi_source.py           🎹 MTC reader
    ├── ltc_source.py            🔊 LTC decoder
    ├── timecode.py              ⏰ SMPTE model
    └── config.py                ⚙️  Settings
```

---

## 🎛️ Usage

<div align="center">

**Display format:** `HH:MM:SS.FF` — hours · minutes · seconds · frames

<br>

| Default colors | Hex |
|:--------------:|:---:|
| 🟢 Digits | `#00FF00` |
| ⬛ Background | `#000000` |
| 🟡 Border | `#D4A017` |

</div>

<br>

1. Launch `python main.py`
2. **Input** menu → choose **MIDI (MTC)** or **Audio (LTC)**
3. Select your MIDI port or audio input device
4. **Settings** menu → customize colors to match your setup

### ⌨️ Keyboard shortcuts

| Shortcut | Action |
|:--------:|:-------|
| `Ctrl+C` | Copy timecode to clipboard |
| `F11` | Toggle fullscreen |

### 📂 Menu reference

| Menu | Items |
|------|-------|
| **File** | Copy timecode, Quit |
| **Edit** | Reset display |
| **Input** | MIDI / LTC source, device selection, restart capture |
| **View** | Always on top, Fullscreen |
| **Settings** | Colors, reset colors, save configuration |
| **Help** | About |

---

## ⚙️ Configuration

Settings are automatically saved to:

```
~/.opentimecodeclock.json
```

You can also save manually via **Settings → Save configuration**.

Supported frame rates: **24 · 25 · 29.97 drop · 30 fps** (auto-detected from MTC/LTC).

---

## 💡 Tips

<div align="center">

| Source | Recommendation |
|:------:|:---------------|
| 🎹 **MIDI MTC** | Best choice — connect a DAW, console, or MTC converter |
| 🔊 **LTC audio** | Use a dedicated line input, clean signal at **−10 to 0 dBFS**, no FX |
| 🖥️ **Display** | Resize the window — the LED display scales automatically |
| 📌 **Overlay** | Enable **View → Always on top** for monitoring while editing |

</div>

---

## 🌿 Branches

| Branch | Stack | Folder |
|--------|-------|--------|
| `main` | Python + tkinter | [`opentimecode/`](opentimecode/) |
| `js-port` | JavaScript + Web APIs | [`web/`](web/) |

---

## 🤝 Contributing

Pull requests are welcome! Feel free to open an [issue](https://github.com/naileclevrai/open-timecode-clock/issues) for bugs or feature ideas.

## Branches

| Branch | Stack | Description |
|--------|-------|-------------|
| `main` | Python + tkinter | Desktop app — [opentimecode/](opentimecode/) |
| `js-port` | JavaScript + Web APIs | Browser port — [web/](web/) |

---

<div align="center">

**Made with ❤️ for live production & broadcast workflows**

<br>

[⬆ Back to top](#-open-timecode-clock)

</div>
