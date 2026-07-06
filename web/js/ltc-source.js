/** LTC audio decoder via Web Audio API */

import { Timecode } from "./timecode.js";

const SYNC_WORD = 0x3ffd;

export class LtcAudioSource {
  constructor(onTimecode, onStatus = () => {}, sampleRate = 48000) {
    this.onTimecode = onTimecode;
    this.onStatus = onStatus;
    this.sampleRate = sampleRate;
    this.context = null;
    this.stream = null;
    this.workNode = null;
    this.sampleBuf = [];
    this.bitBuf = [];
    this.samplesPerBit = sampleRate / 2400;
    this.lastTc = null;
  }

  static isSupported() {
    return typeof navigator !== "undefined" && navigator.mediaDevices?.getUserMedia;
  }

  static async listDevices() {
    if (!LtcAudioSource.isSupported()) return [];
    try {
      await navigator.mediaDevices.getUserMedia({ audio: true });
      const devices = await navigator.mediaDevices.enumerateDevices();
      return devices
        .filter((d) => d.kind === "audioinput")
        .map((d) => ({ id: d.deviceId, name: d.label || `Audio input ${d.deviceId.slice(0, 6)}` }));
    } catch {
      return [];
    }
  }

  get isRunning() {
    return this.context !== null;
  }

  async start(deviceId = "") {
    this.stop();
    if (!LtcAudioSource.isSupported()) {
      this.onStatus("Web Audio not supported");
      return false;
    }

    try {
      const constraints = {
        audio: deviceId
          ? { deviceId: { exact: deviceId }, echoCancellation: false, noiseSuppression: false }
          : { echoCancellation: false, noiseSuppression: false },
      };
      this.stream = await navigator.mediaDevices.getUserMedia(constraints);
      this.context = new AudioContext({ sampleRate: this.sampleRate });
      const source = this.context.createMediaStreamSource(this.stream);

      const bufferSize = 2048;
      this.workNode = this.context.createScriptProcessor(bufferSize, 1, 1);
      this.workNode.onaudioprocess = (e) => {
        const samples = e.inputBuffer.getChannelData(0);
        for (let i = 0; i < samples.length; i++) {
          this.sampleBuf.push(samples[i]);
          if (this.sampleBuf.length > this.sampleRate * 2) this.sampleBuf.shift();
        }
        this.decodeAvailable();
      };

      source.connect(this.workNode);
      this.workNode.connect(this.context.destination);

      const track = this.stream.getAudioTracks()[0];
      const label = track?.label || "default";
      this.onStatus(`LTC audio: ${label} @ ${this.context.sampleRate} Hz`);
      this.sampleRate = this.context.sampleRate;
      this.samplesPerBit = this.sampleRate / 2400;
      return true;
    } catch (err) {
      this.onStatus(`Audio error: ${err.message}`);
      return false;
    }
  }

  stop() {
    if (this.workNode) {
      this.workNode.disconnect();
      this.workNode.onaudioprocess = null;
      this.workNode = null;
    }
    if (this.context) {
      this.context.close();
      this.context = null;
    }
    if (this.stream) {
      this.stream.getTracks().forEach((t) => t.stop());
      this.stream = null;
    }
    this.sampleBuf = [];
    this.bitBuf = [];
    this.lastTc = null;
  }

  decodeAvailable() {
    const minSamples = Math.floor(this.samplesPerBit * 0.5);
    while (this.sampleBuf.length >= minSamples * 2) {
      const bit = this.extractNextBit();
      if (bit === null) break;
      this.bitBuf.push(bit);
      if (this.bitBuf.length > 160) this.bitBuf.shift();
      if (this.bitBuf.length >= 80) this.tryParseFrame();
    }
  }

  extractNextBit() {
    const window = Math.floor(this.samplesPerBit);
    if (this.sampleBuf.length < window) return null;

    const chunk = this.sampleBuf.splice(0, window);
    const threshold = 0.05;
    let transitions = 0;
    let prevSign = chunk[0] > threshold;

    for (let i = 1; i < chunk.length; i++) {
      const sign = chunk[i] > threshold;
      if (sign !== prevSign && Math.abs(chunk[i]) > threshold) {
        transitions++;
        prevSign = sign;
      }
    }
    return transitions >= 2 ? 1 : 0;
  }

  tryParseFrame() {
    const bits = this.bitBuf;
    for (let offset = 0; offset < Math.min(16, bits.length - 79); offset++) {
      const wordBits = bits.slice(offset, offset + 80);
      if (!LtcAudioSource.checkSync(wordBits.slice(0, 16))) continue;
      const tc = LtcAudioSource.parseTimecode(wordBits);
      if (tc && (!this.lastTc || tc.formatDisplay() !== this.lastTc.formatDisplay())) {
        this.lastTc = tc;
        this.onTimecode(tc);
      }
      this.bitBuf.splice(0, offset + 80);
      return;
    }
    if (this.bitBuf.length) this.bitBuf.shift();
  }

  static checkSync(first16) {
    let val = 0;
    for (const b of first16) val = (val << 1) | b;
    return val === SYNC_WORD;
  }

  static parseTimecode(bits) {
    if (bits.length < 80) return null;

    const frames =
      bits.slice(20, 22).reduce((v, b, i) => v | (b << i), 0) * 10 +
      bits.slice(16, 20).reduce((v, b, i) => v | (b << i), 0);
    const seconds =
      bits.slice(28, 31).reduce((v, b, i) => v | (b << i), 0) * 10 +
      bits.slice(24, 28).reduce((v, b, i) => v | (b << i), 0);
    const minutes =
      bits.slice(36, 39).reduce((v, b, i) => v | (b << i), 0) * 10 +
      bits.slice(32, 36).reduce((v, b, i) => v | (b << i), 0);
    const hours =
      bits.slice(44, 46).reduce((v, b, i) => v | (b << i), 0) * 10 +
      bits.slice(40, 44).reduce((v, b, i) => v | (b << i), 0);

    const dropFrame = Boolean(bits[10]);
    const colorFrame = Boolean(bits[11]);
    return Timecode.fromLtcBcd(hours, minutes, seconds, frames, dropFrame, colorFrame);
  }
}
