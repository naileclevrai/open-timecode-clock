# OpenTimecodeClock — JavaScript Port

Web-based rewrite of **OpenTimecodeClock** using the same architecture and features as the Python version.

## Features

- 7-segment LED timecode display (`HH:MM:SS.FF`)
- **Web MIDI API** — MTC quarter-frame + SysEx
- **Web Audio API** — LTC audio decoding
- Windows-style menu bar (File, Edit, Input, View, Settings, Help)
- Configurable colors + `localStorage` persistence
- Blinking **TIMECODE IS NOT RUNNING** warning when signal is stale

## Requirements

- **Chrome** or **Edge** (Web MIDI + microphone access)
- Serve over **localhost** or **HTTPS** (browser security)

## Run

```bash
cd web
npm start
```

Open [http://localhost:5173](http://localhost:5173)

## Project structure

```
web/
├── index.html
├── css/app.css
├── js/
│   ├── app.js              Main UI & menu logic
│   ├── segment-display.js  Canvas 7-segment renderer
│   ├── midi-source.js      Web MIDI MTC reader
│   ├── ltc-source.js       Web Audio LTC decoder
│   ├── timecode.js         SMPTE timecode model
│   └── config.js           localStorage settings
└── package.json
```

## Notes

| Python | JavaScript |
|--------|------------|
| `mido` + `python-rtmidi` | Web MIDI API |
| `sounddevice` | `getUserMedia` + `AudioContext` |
| `tkinter` | HTML Canvas + CSS menu bar |
| `~/.opentimecodeclock.json` | `localStorage` |

## License

MIT
