// Простые синтезированные звуки (WebAudio), без внешних файлов.
let ctx = null;
let enabled = true;

try {
  enabled = localStorage.getItem('bb_sound') !== '0';
} catch (e) {
  /* private mode */
}

function ac() {
  if (!ctx) {
    const Ctor = window.AudioContext || window.webkitAudioContext;
    if (!Ctor) return null;
    ctx = new Ctor();
  }
  if (ctx.state === 'suspended') ctx.resume().catch(() => {});
  return ctx;
}

function tone(freq, duration, opts = {}) {
  if (!enabled) return;
  const a = ac();
  if (!a) return;
  const t0 = a.currentTime + (opts.delay || 0);
  const osc = a.createOscillator();
  const gain = a.createGain();
  osc.type = opts.type || 'sine';
  osc.frequency.setValueAtTime(freq, t0);
  if (opts.to) osc.frequency.exponentialRampToValueAtTime(Math.max(30, opts.to), t0 + duration);
  const peak = opts.gain == null ? 0.16 : opts.gain;
  gain.gain.setValueAtTime(0.0001, t0);
  gain.gain.exponentialRampToValueAtTime(peak, t0 + 0.012);
  gain.gain.exponentialRampToValueAtTime(0.0001, t0 + duration);
  osc.connect(gain).connect(a.destination);
  osc.start(t0);
  osc.stop(t0 + duration + 0.02);
}

export function setSoundEnabled(value) {
  enabled = !!value;
  try {
    localStorage.setItem('bb_sound', enabled ? '1' : '0');
  } catch (e) {
    /* ignore */
  }
}

export function isSoundEnabled() {
  return enabled;
}

export function unlockAudio() {
  ac();
}

export const sfx = {
  pick() {
    tone(520, 0.06, { type: 'triangle', gain: 0.08 });
  },
  place() {
    tone(300, 0.09, { type: 'square', gain: 0.09, to: 210 });
    tone(600, 0.05, { type: 'sine', gain: 0.05, delay: 0.01 });
  },
  fail() {
    tone(150, 0.14, { type: 'sawtooth', gain: 0.1, to: 90 });
  },
  clear(lines, combo) {
    const base = 520 + Math.min(lines, 4) * 60;
    const steps = [0, 4, 7, 12];
    steps.forEach((semi, i) => {
      tone(base * Math.pow(2, semi / 12), 0.16, {
        type: 'triangle',
        gain: 0.1,
        delay: i * 0.055,
      });
    });
    if (combo > 1) {
      tone(base * 2, 0.2, { type: 'sine', gain: 0.07, delay: 0.18 });
    }
  },
  over() {
    [440, 370, 300, 220].forEach((f, i) =>
      tone(f, 0.3, { type: 'triangle', gain: 0.1, delay: i * 0.13 }),
    );
  },
  win() {
    [523, 659, 784, 1046].forEach((f, i) =>
      tone(f, 0.26, { type: 'triangle', gain: 0.11, delay: i * 0.11 }),
    );
  },
  lose() {
    [392, 330, 262, 196].forEach((f, i) =>
      tone(f, 0.32, { type: 'sine', gain: 0.11, delay: i * 0.12 }),
    );
  },
  tick() {
    tone(880, 0.05, { type: 'sine', gain: 0.05 });
  },
  click() {
    tone(660, 0.045, { type: 'sine', gain: 0.05 });
  },
};
