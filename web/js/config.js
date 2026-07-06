/** Persistent settings (localStorage) */

const STORAGE_KEY = "opentimecodeclock.config";

const DEFAULT_COLORS = {
  background: "#000000",
  digit: "#00FF00",
  border: "#D4A017",
  separator: "",
};

export function separatorColor(colors) {
  return colors.separator || colors.digit;
}

export function loadConfig() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return defaultConfig();
    const data = JSON.parse(raw);
    return {
      ...defaultConfig(),
      ...data,
      colors: { ...DEFAULT_COLORS, ...(data.colors || {}) },
    };
  } catch {
    return defaultConfig();
  }
}

export function saveConfig(config) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(config));
}

function defaultConfig() {
  return {
    source: "midi",
    midiInputId: "",
    audioInputId: "",
    alwaysOnTop: false,
    colors: { ...DEFAULT_COLORS },
  };
}
