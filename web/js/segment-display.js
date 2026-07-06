/** Canvas 7-segment LED display */

const DIGIT_SEGMENTS = {
  "0": [1, 1, 1, 1, 1, 1, 0],
  "1": [0, 1, 1, 0, 0, 0, 0],
  "2": [1, 1, 0, 1, 1, 0, 1],
  "3": [1, 1, 1, 1, 0, 0, 1],
  "4": [0, 1, 1, 0, 0, 1, 1],
  "5": [1, 0, 1, 1, 0, 1, 1],
  "6": [1, 0, 1, 1, 1, 1, 1],
  "7": [1, 1, 1, 0, 0, 0, 0],
  "8": [1, 1, 1, 1, 1, 1, 1],
  "9": [1, 1, 1, 1, 0, 1, 1],
};

export const STOPPED_MESSAGE = "TIMECODE IS NOT RUNNING";
export const STOPPED_COLOR = "#FF2222";
const BLINK_INTERVAL_MS = 550;

export class SegmentDisplay {
  constructor(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.digitColor = "#00FF00";
    this.bgColor = "#000000";
    this.borderColor = "#D4A017";
    this.separatorColor = "#00FF00";
    this.text = "00:00:00.00";
    this.warningActive = false;
    this.blinkVisible = true;
    this.blinkTimer = null;
    this.resizeObserver = new ResizeObserver(() => this.redraw());
    this.resizeObserver.observe(canvas.parentElement || canvas);
  }

  setColors({ digit, background, border, separator } = {}) {
    if (digit != null) {
      this.digitColor = digit;
      if (separator == null) this.separatorColor = digit;
    }
    if (background != null) this.bgColor = background;
    if (border != null) this.borderColor = border;
    if (separator != null) this.separatorColor = separator;
    this.redraw();
  }

  setText(text) {
    if (text === this.text) return;
    this.text = text;
    this.redraw();
  }

  setStoppedWarning(active) {
    if (active === this.warningActive) return;
    this.warningActive = active;
    if (active) {
      this.blinkVisible = true;
      this.scheduleBlink();
    } else {
      this.stopBlink();
    }
    this.redraw();
  }

  scheduleBlink() {
    this.stopBlinkTimer();
    this.blinkTimer = setInterval(() => {
      if (!this.warningActive) return;
      this.blinkVisible = !this.blinkVisible;
      this.redraw();
    }, BLINK_INTERVAL_MS);
  }

  stopBlink() {
    this.stopBlinkTimer();
    this.blinkVisible = true;
  }

  stopBlinkTimer() {
    if (this.blinkTimer) {
      clearInterval(this.blinkTimer);
      this.blinkTimer = null;
    }
  }

  redraw() {
    const canvas = this.canvas;
    const dpr = window.devicePixelRatio || 1;
    const rect = canvas.getBoundingClientRect();
    canvas.width = Math.max(rect.width * dpr, 100);
    canvas.height = Math.max(rect.height * dpr, 40);

    const ctx = this.ctx;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const w = rect.width;
    const h = rect.height;

    ctx.fillStyle = this.bgColor;
    ctx.fillRect(0, 0, w, h);
    ctx.strokeStyle = this.borderColor;
    ctx.lineWidth = 1;
    ctx.strokeRect(0.5, 0.5, w - 1, h - 1);

    const chars = [...this.text];
    const nDigits = chars.filter((c) => /\d/.test(c)).length;
    const nSeps = chars.length - nDigits;

    const padX = w * 0.04;
    const padY = h * 0.12;
    const usableW = w - 2 * padX;
    const usableH = h - 2 * padY;
    const digitW = usableW / (nDigits * 1.15 + nSeps * 0.35);
    const sepW = digitW * 0.35;
    const gap = digitW * 0.12;
    let x = padX;
    const cy = padY + usableH / 2;

    for (const ch of chars) {
      if (/\d/.test(ch)) {
        this.drawDigit(x, padY, digitW - gap, usableH, ch);
        x += digitW;
      } else if (ch === ":" || ch === ".") {
        this.drawSeparator(x + sepW * 0.2, cy, sepW * 0.6, ch);
        x += sepW;
      }
    }

    if (this.warningActive && this.blinkVisible) {
      this.drawWarning(w, h);
    }
  }

  drawDigit(x, y, dw, dh, digit) {
    const segs = DIGIT_SEGMENTS[digit] || DIGIT_SEGMENTS["8"];
    const sw = Math.max(dw * 0.14, 3);
    const chamfer = sw * 0.45;
    const segGap = sw * 0.28;

    const ix = x + segGap;
    const iy = y + segGap;
    const iw = dw - 2 * segGap;
    const ih = dh - 2 * segGap;

    const yA = iy;
    const yF = iy + sw + segGap;
    const yG = yF + (ih - 3 * sw - 4 * segGap) / 2 + segGap;
    const yE = yG + sw + segGap;
    const yD = iy + ih - sw;

    const vhTop = yG - segGap - yF;
    const vhBot = yD - yE;
    const horizX = ix + sw / 2;
    const horizLen = iw - sw;
    const leftX = ix;
    const rightX = ix + iw - sw;

    const parts = [
      [segs[0], hexHoriz(horizX, yA, horizLen, sw, chamfer, false, true)],
      [segs[1], hexVert(rightX, yF, vhTop, sw, chamfer)],
      [segs[2], hexVert(rightX, yE, vhBot, sw, chamfer, true)],
      [segs[3], hexHoriz(horizX, yD, horizLen, sw, chamfer, true, false)],
      [segs[4], hexVert(leftX, yE, vhBot, sw, chamfer, true)],
      [segs[5], hexVert(leftX, yF, vhTop, sw, chamfer)],
      [segs[6], hexHoriz(horizX, yG, horizLen, sw, chamfer)],
    ];

    const ctx = this.ctx;
    ctx.fillStyle = this.digitColor;
    for (const [on, pts] of parts) {
      if (!on) continue;
      ctx.beginPath();
      ctx.moveTo(pts[0][0], pts[0][1]);
      for (let i = 1; i < pts.length; i++) ctx.lineTo(pts[i][0], pts[i][1]);
      ctx.closePath();
      ctx.fill();
    }
  }

  drawSeparator(x, cy, size, kind) {
    const dotR = Math.max(size * 0.22, 2);
    const color = this.separatorColor;
    if (kind === ":") {
      const offset = size * 0.55;
      this.fillOctagon(x, cy - offset, dotR, color);
      this.fillOctagon(x, cy + offset, dotR, color);
    } else {
      this.fillOctagon(x, cy + size * 0.35, dotR, color);
    }
  }

  fillOctagon(cx, cy, r, color) {
    const ctx = this.ctx;
    ctx.fillStyle = color;
    ctx.beginPath();
    for (let i = 0; i < 8; i++) {
      const angle = (Math.PI / 4) * i - Math.PI / 8;
      const px = cx + r * Math.cos(angle);
      const py = cy + r * Math.sin(angle);
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    }
    ctx.closePath();
    ctx.fill();
  }

  drawWarning(w, h) {
    const ctx = this.ctx;
    const fontSize = Math.max(h * 0.075, 8);
    ctx.font = `bold ${fontSize}px "Segoe UI", system-ui, sans-serif`;
    ctx.fillStyle = STOPPED_COLOR;
    ctx.textAlign = "center";
    ctx.textBaseline = "bottom";
    ctx.fillText(STOPPED_MESSAGE, w / 2, h - Math.max(h * 0.1, 10));
  }
}

function hexHoriz(x, y, length, t, chamfer, flatTop = false, flatBottom = false) {
  const c = Math.min(chamfer, length / 4, t / 2);
  if (flatTop) {
    return [[x, y], [x + length, y], [x + length, y + t - c], [x + length - c, y + t], [x + c, y + t], [x, y + t - c]];
  }
  if (flatBottom) {
    return [[x + c, y], [x + length - c, y], [x + length, y + c], [x + length, y + t], [x, y + t], [x, y + c]];
  }
  return [
    [x + c, y], [x + length - c, y], [x + length, y + c], [x + length, y + t - c],
    [x + length - c, y + t], [x + c, y + t], [x, y + t - c], [x, y + c],
  ];
}

function hexVert(x, y, length, t, chamfer, flatBottom = false) {
  const c = Math.min(chamfer, length / 4, t / 2);
  if (flatBottom) {
    return [[x + c, y], [x + t - c, y], [x + t, y + c], [x + t, y + length], [x, y + length], [x, y + c]];
  }
  return [
    [x + c, y], [x + t - c, y], [x + t, y + c], [x + t, y + length - c],
    [x + t - c, y + length], [x + c, y + length], [x, y + length - c], [x, y + c],
  ];
}
