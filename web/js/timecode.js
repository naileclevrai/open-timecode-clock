/** SMPTE timecode utilities */

export const FrameRate = {
  FPS_24: 24,
  FPS_25: 25,
  FPS_2997_DF: 29.97,
  FPS_30: 30,

  fromMtc(code) {
    const map = {
      0: FrameRate.FPS_24,
      1: FrameRate.FPS_25,
      2: FrameRate.FPS_2997_DF,
      3: FrameRate.FPS_30,
    };
    return map[code & 0x03] ?? FrameRate.FPS_25;
  },

  maxFrames(rate) {
    if (rate === FrameRate.FPS_24) return 24;
    if (rate === FrameRate.FPS_25) return 25;
    return 30;
  },
};

export class Timecode {
  constructor(hours = 0, minutes = 0, seconds = 0, frames = 0, frameRate = FrameRate.FPS_25) {
    this.hours = hours;
    this.minutes = minutes;
    this.seconds = seconds;
    this.frames = frames;
    this.frameRate = frameRate;
  }

  normalize() {
    const maxF = FrameRate.maxFrames(this.frameRate);
    if (this.frames >= maxF) {
      const carry = Math.floor(this.frames / maxF);
      this.frames %= maxF;
      this.seconds += carry;
    }
    if (this.seconds >= 60) {
      const carry = Math.floor(this.seconds / 60);
      this.seconds %= 60;
      this.minutes += carry;
    }
    if (this.minutes >= 60) {
      const carry = Math.floor(this.minutes / 60);
      this.minutes %= 60;
      this.hours = (this.hours + carry) % 24;
    }
    return this;
  }

  formatDisplay(separatorFrames = ".") {
    const pad = (n) => String(n).padStart(2, "0");
    return `${pad(this.hours)}:${pad(this.minutes)}:${pad(this.seconds)}${separatorFrames}${pad(this.frames)}`;
  }

  static fromLtcBcd(hours, minutes, seconds, frames, dropFrame, colorFrame) {
    const rate = dropFrame
      ? FrameRate.FPS_2997_DF
      : colorFrame
        ? FrameRate.FPS_30
        : FrameRate.FPS_25;
    return new Timecode(hours, minutes, seconds, frames, rate).normalize();
  }
}
