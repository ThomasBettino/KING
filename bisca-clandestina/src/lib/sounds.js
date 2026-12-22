// Effetti sonori sintetizzati con WebAudio: nessun file da scaricare, funziona offline.
let ctx = null;
let muted = false;
let noiseBuf = null;

export const setMuted = (m) => (muted = m);
export const isMuted = () => muted;

function ac() {
  if (!ctx) {
    const C = window.AudioContext || window.webkitAudioContext;
    if (!C) return null;
    ctx = new C();
  }
  // "interrupted" su iPhone: dopo una telefonata o dopo aver usato il microfono
  if (ctx.state === 'suspended' || ctx.state === 'interrupted') {
    const p = ctx.resume();
    if (p && p.catch) p.catch(() => {});
  }
  return ctx;
}
/** Da chiamare dentro un gesto utente per "sbloccare" l'audio su iOS */
export const unlockAudio = () => ac();

function tone(c, { f, f2, t = 0, d = 0.2, type = 'sine', v = 0.25, vib = 0 }) {
  const o = c.createOscillator();
  const g = c.createGain();
  const t0 = c.currentTime + t;
  o.type = type;
  o.frequency.setValueAtTime(f, t0);
  if (f2) o.frequency.exponentialRampToValueAtTime(f2, t0 + d);
  if (vib) {
    const l = c.createOscillator();
    const lg = c.createGain();
    l.frequency.value = 6;
    lg.gain.value = vib;
    l.connect(lg).connect(o.frequency);
    l.start(t0);
    l.stop(t0 + d + 0.05);
  }
  g.gain.setValueAtTime(0.0001, t0);
  g.gain.exponentialRampToValueAtTime(v, t0 + 0.015);
  g.gain.exponentialRampToValueAtTime(0.0001, t0 + d);
  o.connect(g).connect(c.destination);
  o.start(t0);
  o.stop(t0 + d + 0.05);
}

function noise(c, { t = 0, d = 0.2, v = 0.2, hp = 0, lp = 0 }) {
  if (!noiseBuf) {
    noiseBuf = c.createBuffer(1, c.sampleRate * 1.5, c.sampleRate);
    const data = noiseBuf.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
  }
  const s = c.createBufferSource();
  s.buffer = noiseBuf;
  const g = c.createGain();
  const t0 = c.currentTime + t;
  g.gain.setValueAtTime(v, t0);
  g.gain.exponentialRampToValueAtTime(0.0001, t0 + d);
  let node = s;
  if (hp) {
    const f = c.createBiquadFilter();
    f.type = 'highpass';
    f.frequency.value = hp;
    node.connect(f);
    node = f;
  }
  if (lp) {
    const f = c.createBiquadFilter();
    f.type = 'lowpass';
    f.frequency.value = lp;
    node.connect(f);
    node = f;
  }
  node.connect(g).connect(c.destination);
  s.start(t0);
  s.stop(t0 + d + 0.05);
}

export const SOUNDS = {
  cash: {
    label: 'Ka-ching!',
    emoji: '💰',
    play: (c) => {
      noise(c, { d: 0.05, v: 0.25, hp: 4000 });
      tone(c, { f: 1568, t: 0.04, d: 0.9, type: 'triangle', v: 0.22 });
      tone(c, { f: 2093, t: 0.14, d: 1.1, type: 'triangle', v: 0.22 });
      tone(c, { f: 3136, t: 0.2, d: 0.6, type: 'sine', v: 0.08 });
      for (let i = 0; i < 6; i++) tone(c, { f: 2400 + Math.random() * 1800, t: 0.45 + i * 0.07, d: 0.18, type: 'sine', v: 0.09 });
    },
  },
  gallo: {
    label: 'Chicchirichì',
    emoji: '🐓',
    play: (c) => {
      const n = [
        { f: 620, f2: 820, t: 0, d: 0.12 },
        { f: 820, f2: 960, t: 0.14, d: 0.1 },
        { f: 700, f2: 1050, t: 0.28, d: 0.14 },
        { f: 1050, f2: 1180, t: 0.46, d: 0.12 },
        { f: 1180, f2: 620, t: 0.62, d: 0.85, vib: 40 },
      ];
      n.forEach((x) => tone(c, { ...x, type: 'sawtooth', v: 0.13 }));
    },
  },
  drama: {
    label: 'Dun dun DUNNN',
    emoji: '🎭',
    play: (c) => {
      tone(c, { f: 110, t: 0, d: 0.5, type: 'sawtooth', v: 0.3 });
      tone(c, { f: 110, t: 0.6, d: 0.5, type: 'sawtooth', v: 0.3 });
      tone(c, { f: 82, f2: 70, t: 1.2, d: 1.8, type: 'sawtooth', v: 0.35 });
      tone(c, { f: 123, t: 1.2, d: 1.8, type: 'square', v: 0.08 });
      noise(c, { t: 1.2, d: 1.5, v: 0.25, lp: 400 });
    },
  },
  trombone: {
    label: 'Wah wah waaah',
    emoji: '📉',
    play: (c) => {
      tone(c, { f: 392, f2: 380, d: 0.45, type: 'sawtooth', v: 0.18 });
      tone(c, { f: 370, f2: 358, t: 0.5, d: 0.45, type: 'sawtooth', v: 0.18 });
      tone(c, { f: 349, f2: 335, t: 1.0, d: 0.45, type: 'sawtooth', v: 0.18 });
      tone(c, { f: 330, f2: 196, t: 1.5, d: 1.4, type: 'sawtooth', v: 0.2, vib: 14 });
    },
  },
  horn: {
    label: 'Clacson',
    emoji: '📯',
    play: (c) => {
      [440, 554, 659].forEach((f) => tone(c, { f, f2: f * 0.97, d: 1.0, type: 'sawtooth', v: 0.12 }));
    },
  },
  beep: {
    label: 'Bip',
    emoji: '⏰',
    play: (c) => tone(c, { f: 880, d: 0.18, type: 'square', v: 0.12 }),
  },
};

// Effetti dell'app che non si scelgono nel timer
const FX = {
  /** carta che si strappa */
  rip: (c) => {
    for (let i = 0; i < 8; i++) noise(c, { t: i * 0.03 + Math.random() * 0.012, d: 0.04 + Math.random() * 0.05, v: 0.14 + Math.random() * 0.14, hp: 1400 + Math.random() * 2600 });
    noise(c, { t: 0.01, d: 0.3, v: 0.1, hp: 800, lp: 5000 });
  },
  /* poker online */
  card: (c) => noise(c, { d: 0.09, v: 0.22, hp: 2200, lp: 9000 }),
  deal: (c) => {
    for (let i = 0; i < 4; i++) noise(c, { t: i * 0.09, d: 0.07, v: 0.18, hp: 2400, lp: 9000 });
  },
  chip: (c) => {
    tone(c, { f: 2600, f2: 2200, d: 0.05, type: 'triangle', v: 0.12 });
    tone(c, { f: 3100, f2: 2700, t: 0.045, d: 0.05, type: 'triangle', v: 0.1 });
    tone(c, { f: 2400, t: 0.1, d: 0.06, type: 'triangle', v: 0.08 });
  },
  knock: (c) => {
    tone(c, { f: 180, f2: 90, d: 0.08, type: 'sine', v: 0.4 });
    tone(c, { f: 170, f2: 85, t: 0.13, d: 0.08, type: 'sine', v: 0.35 });
  },
  fold: (c) => noise(c, { d: 0.22, v: 0.12, hp: 600, lp: 3000 }),
  turn: (c) => {
    tone(c, { f: 660, d: 0.12, type: 'sine', v: 0.2 });
    tone(c, { f: 990, t: 0.12, d: 0.2, type: 'sine', v: 0.2 });
  },
  win: (c) => [523, 659, 784, 1047].forEach((f, i) => tone(c, { f, t: i * 0.09, d: 0.25, type: 'triangle', v: 0.16 })),
  /** All-in: una valanga di fiches spinte in mezzo e poi il colpo di scena (dun dun DUNNN) */
  allin: (c) => {
    for (let i = 0; i < 12; i++) tone(c, { f: 2100 + Math.random() * 1500, f2: 1800 + Math.random() * 700, t: i * 0.032 + Math.random() * 0.012, d: 0.05, type: 'triangle', v: 0.09 });
    noise(c, { d: 0.4, v: 0.1, hp: 2500, lp: 9000 });
    tone(c, { f: 147, t: 0.5, d: 0.2, type: 'sawtooth', v: 0.24 });
    tone(c, { f: 147, t: 0.76, d: 0.2, type: 'sawtooth', v: 0.24 });
    tone(c, { f: 110, f2: 98, t: 1.02, d: 1.2, type: 'sawtooth', v: 0.3 });
    tone(c, { f: 220, f2: 196, t: 1.02, d: 1.2, type: 'square', v: 0.05 });
    noise(c, { t: 1.02, d: 1, v: 0.2, lp: 450 });
  },
  /** chat del tavolo: arriva un messaggio */
  msg: (c) => {
    tone(c, { f: 740, f2: 1180, d: 0.09, type: 'sine', v: 0.16 });
    tone(c, { f: 1180, t: 0.08, d: 0.16, type: 'sine', v: 0.11 });
  },
  /** chiamata del tavolo: qualcuno la apre (due squilli leggeri) */
  ring: (c) => {
    [0, 0.42].forEach((t) => {
      tone(c, { f: 880, t, d: 0.16, type: 'sine', v: 0.13, vib: 18 });
      tone(c, { f: 1320, t: t + 0.01, d: 0.14, type: 'sine', v: 0.06 });
    });
  },
  /** chiamata: entra qualcuno (o entro io) */
  callin: (c) => {
    tone(c, { f: 587, d: 0.13, type: 'sine', v: 0.15 });
    tone(c, { f: 880, t: 0.12, d: 0.2, type: 'sine', v: 0.15 });
  },
  /** chiamata: esce qualcuno (o riattacco io) */
  callout: (c) => {
    tone(c, { f: 880, d: 0.13, type: 'sine', v: 0.13 });
    tone(c, { f: 523, t: 0.12, d: 0.24, type: 'sine', v: 0.13 });
  },
  /** il Bar: due bicchieri che fanno cin cin */
  clink: (c) => {
    [0, 0.17].forEach((t, i) => {
      tone(c, { f: i ? 2794 : 2637, t, d: 0.55, type: 'sine', v: 0.11 });
      tone(c, { f: i ? 3951 : 3729, t: t + 0.004, d: 0.32, type: 'sine', v: 0.05 });
      tone(c, { f: 6200, t, d: 0.06, type: 'triangle', v: 0.04 });
    });
  },
};

export function play(name) {
  if (muted) return;
  const c = ac();
  const s = SOUNDS[name]?.play || FX[name];
  if (c && s) s(c);
}

export const buzz = (pattern = [200, 80, 200]) => {
  try {
    navigator.vibrate && navigator.vibrate(pattern);
  } catch {
    /* ignore */
  }
};
