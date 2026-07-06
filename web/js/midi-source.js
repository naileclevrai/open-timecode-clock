/** Web MIDI Time Code (MTC quarter-frame + SysEx) */

import { FrameRate, Timecode } from "./timecode.js";

export class MidiTimecodeSource {
  constructor(onTimecode, onStatus = () => {}) {
    this.onTimecode = onTimecode;
    this.onStatus = onStatus;
    this.access = null;
    this.input = null;
    this.qfBuffer = {};
    this.lastQfTime = 0;
    this.frameRate = FrameRate.FPS_25;
  }

  static isSupported() {
    return typeof navigator !== "undefined" && "requestMIDIAccess" in navigator;
  }

  static async listInputs() {
    if (!MidiTimecodeSource.isSupported()) return [];
    const access = await navigator.requestMIDIAccess({ sysex: true });
    return [...access.inputs.values()].map((input) => ({
      id: input.id,
      name: input.name || "Unnamed MIDI input",
    }));
  }

  get isRunning() {
    return this.input !== null;
  }

  async start(inputId = "") {
    this.stop();
    if (!MidiTimecodeSource.isSupported()) {
      this.onStatus("Web MIDI not supported — use Chrome or Edge");
      return false;
    }

    try {
      this.access = await navigator.requestMIDIAccess({ sysex: true });
      const inputs = [...this.access.inputs.values()];
      if (!inputs.length) {
        this.onStatus("No MIDI input detected");
        return false;
      }

      this.input = inputs.find((i) => i.id === inputId) || inputs[0];

      this.qfBuffer = {};
      this.input.onmidimessage = (e) => this.handleMessage(e.data);
      this.onStatus(`MIDI: ${this.input.name}`);
      return true;
    } catch (err) {
      this.onStatus(`MIDI error: ${err.message}`);
      return false;
    }
  }

  stop() {
    if (this.input) {
      this.input.onmidimessage = null;
      this.input = null;
    }
    this.access = null;
    this.qfBuffer = {};
  }

  handleMessage(data) {
    const status = data[0];
    // Quarter-frame: 0xF1
    if (status === 0xf1 && data.length >= 2) {
      const value = data[1];
      const frameType = (value >> 4) & 0x07;
      const frameValue = value & 0x0f;
      this.handleQuarterFrame(frameType, frameValue);
      return;
    }
    // SysEx: 0xF0 ... 0xF7
    if (status === 0xf0) {
      this.handleSysex(data.slice(1, -1));
    }
  }

  handleQuarterFrame(frameType, value) {
    const now = performance.now();
    if (now - this.lastQfTime > 50) this.qfBuffer = {};
    this.lastQfTime = now;

    this.qfBuffer[frameType] = value;
    if (frameType === 7) this.frameRate = FrameRate.fromMtc(value);

    if (Object.keys(this.qfBuffer).length === 8) {
      const tc = this.assembleQuarterFrames();
      if (tc) this.onTimecode(tc);
      this.qfBuffer = {};
    }
  }

  assembleQuarterFrames() {
    try {
      const q = this.qfBuffer;
      const frames = ((q[1] ?? 0) & 0x03) << 4 | ((q[0] ?? 0) & 0x0f);
      const seconds = ((q[3] ?? 0) & 0x03) << 4 | ((q[2] ?? 0) & 0x0f);
      const minutes = ((q[5] ?? 0) & 0x03) << 4 | ((q[4] ?? 0) & 0x0f);
      const hours = (((q[7] ?? 0) >> 1) & 0x01) << 4 | ((q[6] ?? 0) & 0x0f);
      return new Timecode(hours, minutes, seconds, frames, this.frameRate).normalize();
    } catch {
      return null;
    }
  }

  handleSysex(data) {
    // MTC full: F0 7F 7F 01 01 hr mn sc fr ff F7 → data without F0/F7
    if (data.length < 9) return;
    if (data[0] !== 0x7f || data[1] !== 0x7f || data[2] !== 0x01 || data[3] !== 0x01) return;
    const hr = data[4];
    const mn = data[5];
    const sc = data[6];
    const fr = data[7];
    const rate = FrameRate.fromMtc((hr >> 5) & 0x03);
    this.onTimecode(
      new Timecode(hr & 0x1f, mn & 0x3f, sc & 0x3f, fr & 0x1f, rate).normalize()
    );
  }
}
