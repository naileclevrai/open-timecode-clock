/** Main application — JavaScript port of OpenTimecodeClock */

import { loadConfig, saveConfig, separatorColor } from "./config.js";
import { Timecode } from "./timecode.js";
import { SegmentDisplay } from "./segment-display.js";
import { MidiTimecodeSource } from "./midi-source.js";
import { LtcAudioSource } from "./ltc-source.js";

const STALE_SECONDS = 1.5;
const CHECK_MS = 400;
const DEFAULT_COLORS = {
  background: "#000000",
  digit: "#00FF00",
  border: "#D4A017",
  separator: "",
};

class OpenTimecodeApp {
  constructor() {
    this.config = loadConfig();
    this.currentTc = new Timecode();
    this.lastTcTime = null;

    this.canvas = document.getElementById("display");
    this.display = new SegmentDisplay(this.canvas);
    this.statusLeft = document.getElementById("status-left");
    this.statusRight = document.getElementById("status-right");
    this.pickerDialog = document.getElementById("picker-dialog");
    this.pickerTitle = document.getElementById("picker-title");
    this.pickerSelect = document.getElementById("picker-select");
    this.colorInput = document.getElementById("color-input");

    this.midi = new MidiTimecodeSource(
      (tc) => this.onTimecode(tc),
      (msg) => this.setStatus(msg)
    );
    this.ltc = new LtcAudioSource(
      (tc) => this.onTimecode(tc),
      (msg) => this.setStatus(msg)
    );

    this.applyColors();
    this.display.setText(this.currentTc.formatDisplay());
    this.display.setStoppedWarning(true);

    this.setupMenus();
    this.setupKeyboard();
    this.setupSourceRadios();

    setTimeout(() => this.restartCapture(), 300);
    setInterval(() => this.checkTimecodeRunning(), CHECK_MS);
  }

  applyColors() {
    const c = this.config.colors;
    document.body.style.background = c.background;
    this.display.setColors({
      digit: c.digit,
      background: c.background,
      border: c.border,
      separator: separatorColor(c),
    });
  }

  onTimecode(tc) {
    this.currentTc = tc;
    this.lastTcTime = performance.now();
    this.display.setText(tc.formatDisplay());
    this.display.setStoppedWarning(false);
    this.statusRight.textContent = `${tc.frameRate} fps`;
  }

  checkTimecodeRunning() {
    const running =
      this.lastTcTime !== null && (performance.now() - this.lastTcTime) / 1000 < STALE_SECONDS;
    this.display.setStoppedWarning(!running);
  }

  setStatus(msg) {
    this.statusLeft.textContent = msg;
  }

  getSource() {
    return document.querySelector('input[name="source"]:checked')?.value || "midi";
  }

  async restartCapture() {
    this.midi.stop();
    this.ltc.stop();
    this.lastTcTime = null;
    this.display.setStoppedWarning(true);

    const source = this.getSource();
    this.config.source = source;

    if (source === "midi") {
      await this.midi.start(this.config.midiInputId);
    } else {
      await this.ltc.start(this.config.audioInputId);
    }
  }

  setupSourceRadios() {
    document.querySelectorAll('input[name="source"]').forEach((radio) => {
      radio.checked = radio.value === this.config.source;
      radio.addEventListener("change", () => this.restartCapture());
    });
  }

  setupMenus() {
    document.querySelectorAll(".menu").forEach((menu) => {
      const trigger = menu.querySelector(".menu-trigger");
      trigger.addEventListener("click", (e) => {
        e.stopPropagation();
        const open = menu.classList.contains("open");
        this.closeMenus();
        if (!open) menu.classList.add("open");
      });
    });

    document.addEventListener("click", () => this.closeMenus());

    document.querySelectorAll("[data-action]").forEach((btn) => {
      btn.addEventListener("click", (e) => {
        e.stopPropagation();
        this.closeMenus();
        this.handleAction(btn.dataset.action);
      });
    });
  }

  closeMenus() {
    document.querySelectorAll(".menu.open").forEach((m) => m.classList.remove("open"));
  }

  async handleAction(action) {
    switch (action) {
      case "copy":
        this.copyTimecode();
        break;
      case "quit":
        window.close();
        break;
      case "reset-display":
        this.resetDisplay();
        break;
      case "pick-midi":
        await this.pickMidi();
        break;
      case "pick-audio":
        await this.pickAudio();
        break;
      case "restart":
        await this.restartCapture();
        break;
      case "fullscreen":
        this.toggleFullscreen();
        break;
      case "color-digit":
        await this.pickColor("digit", "Digit Color");
        break;
      case "color-bg":
        await this.pickColor("background", "Background Color");
        break;
      case "color-border":
        await this.pickColor("border", "Border Color");
        break;
      case "color-sep":
        await this.pickColor("separator", "Separator Color");
        break;
      case "reset-colors":
        this.config.colors = { ...DEFAULT_COLORS };
        this.applyColors();
        break;
      case "save-config":
        saveConfig(this.config);
        this.setStatus("Configuration saved");
        break;
      case "about":
        alert(
          "OpenTimecodeClock v1.0.0 (JavaScript port)\n\n" +
            "Lightweight SMPTE timecode reader.\n" +
            "Sources: Web MIDI (MTC) and Web Audio (LTC).\n\n" +
            "Runs in Chrome / Edge."
        );
        break;
    }
  }

  setupKeyboard() {
    document.addEventListener("keydown", (e) => {
      if (e.ctrlKey && e.key.toLowerCase() === "c") {
        e.preventDefault();
        this.copyTimecode();
      }
      if (e.key === "F11") {
        e.preventDefault();
        this.toggleFullscreen();
      }
    });
  }

  copyTimecode() {
    const text = this.currentTc.formatDisplay();
    navigator.clipboard.writeText(text).then(
      () => this.setStatus(`Copied: ${text}`),
      () => this.setStatus("Clipboard unavailable")
    );
  }

  resetDisplay() {
    this.currentTc = new Timecode();
    this.lastTcTime = null;
    this.display.setText(this.currentTc.formatDisplay());
    this.display.setStoppedWarning(true);
    this.statusRight.textContent = "";
  }

  toggleFullscreen() {
    if (!document.fullscreenElement) {
      document.documentElement.requestFullscreen?.();
      document.body.classList.add("fullscreen");
    } else {
      document.exitFullscreen?.();
      document.body.classList.remove("fullscreen");
    }
  }

  async pickFromList(title, items, currentId) {
    this.pickerTitle.textContent = title;
    this.pickerSelect.innerHTML = "";
    for (const item of items) {
      const opt = document.createElement("option");
      opt.value = item.id;
      opt.textContent = item.name;
      if (item.id === currentId) opt.selected = true;
      this.pickerSelect.appendChild(opt);
    }
    if (!items.length) {
      alert(`No ${title.toLowerCase()} found.`);
      return null;
    }
    const result = await this.pickerDialog.showModal();
    return result === "ok" ? this.pickerSelect.value : null;
  }

  async pickMidi() {
    if (!MidiTimecodeSource.isSupported()) {
      alert("Web MIDI not supported.\n\nUse Chrome or Edge over HTTPS/localhost.");
      return;
    }
    const inputs = await MidiTimecodeSource.listInputs();
    const id = await this.pickFromList("MIDI Port", inputs, this.config.midiInputId);
    if (id) {
      this.config.midiInputId = id;
      if (this.getSource() === "midi") await this.restartCapture();
    }
  }

  async pickAudio() {
    const devices = await LtcAudioSource.listDevices();
    const id = await this.pickFromList("Audio Device", devices, this.config.audioInputId);
    if (id) {
      this.config.audioInputId = id;
      if (this.getSource() === "ltc") await this.restartCapture();
    }
  }

  pickColor(key, title) {
    return new Promise((resolve) => {
      this.colorInput.value = this.config.colors[key] || DEFAULT_COLORS[key] || "#000000";
      this.colorInput.onchange = () => {
        this.config.colors[key] = this.colorInput.value;
        this.applyColors();
        resolve();
      };
      this.colorInput.click();
    });
  }
}

new OpenTimecodeApp();
