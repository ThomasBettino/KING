// I vocali della chat del tavolo: microfono, compressione e riproduzione.
//
// Niente MediaRecorder: ogni telefono registra in un formato suo (iPhone mp4, Android webm) e non tutti
// sanno riprodurre quello degli altri. Qui si prende il suono "crudo" con Web Audio, lo si porta a 16 kHz
// e lo si comprime con IMA ADPCM (4 bit a campione: 8 KB al secondo). Lo decodifica questo stesso file su
// qualunque telefono e si ascolta come WAV con un normale <audio>, che su iPhone suona anche col
// silenzioso (i suoni fatti con Web Audio invece no).

export const VOICE_RATE = 16000; // campioni al secondo
export const VOICE_MAX_S = 30; // un vocale dura al massimo così
export const VOICE_MIN_S = 0.5; // più corto è un tocco per sbaglio
export const WAVE_BARS = 28; // barrette del disegno del vocale

const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
const quiet = (p) => {
  if (p && p.catch) p.catch(() => {});
};

/* ───────────── IMA ADPCM ───────────── */

const STEPS = [
  7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66, 73, 80, 88, 97, 107, 118, 130, 143, 157, 173, 190, 209, 230,
  253, 279, 307, 337, 371, 408, 449, 494, 544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411, 1552, 1707, 1878, 2066, 2272, 2499, 2749, 3024, 3327,
  3660, 4026, 4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442, 11487, 12635, 13899, 15289, 16818, 18500, 20350, 22385, 24623, 27086, 29794,
  32767,
];
const INDEX = [-1, -1, -1, -1, 2, 4, 6, 8];

/** Int16Array → 4 bit a campione (due campioni per byte, prima il nibble basso) */
export function adpcmEncode(pcm) {
  const out = new Uint8Array(Math.ceil(pcm.length / 2));
  let pred = 0;
  let index = 0;
  for (let i = 0; i < pcm.length; i++) {
    const step = STEPS[index];
    let diff = pcm[i] - pred;
    let code = 0;
    if (diff < 0) {
      code = 8;
      diff = -diff;
    }
    let delta = step >> 3;
    if (diff >= step) {
      code |= 4;
      diff -= step;
      delta += step;
    }
    if (diff >= step >> 1) {
      code |= 2;
      diff -= step >> 1;
      delta += step >> 1;
    }
    if (diff >= step >> 2) {
      code |= 1;
      delta += step >> 2;
    }
    // il predittore va aggiornato esattamente come farà chi decodifica
    pred = clamp(code & 8 ? pred - delta : pred + delta, -32768, 32767);
    index = clamp(index + INDEX[code & 7], 0, 88);
    if (i & 1) out[i >> 1] |= code << 4;
    else out[i >> 1] = code;
  }
  return out;
}

/** Il contrario: n campioni Int16 */
export function adpcmDecode(bytes, n) {
  const out = new Int16Array(n);
  let pred = 0;
  let index = 0;
  for (let i = 0; i < n; i++) {
    const b = bytes[i >> 1] || 0;
    const code = i & 1 ? b >> 4 : b & 15;
    const step = STEPS[index];
    let delta = step >> 3;
    if (code & 4) delta += step;
    if (code & 2) delta += step >> 1;
    if (code & 1) delta += step >> 2;
    pred = clamp(code & 8 ? pred - delta : pred + delta, -32768, 32767);
    index = clamp(index + INDEX[code & 7], 0, 88);
    out[i] = pred;
  }
  return out;
}

/* ───────────── dal microfono al vocale pronto ───────────── */

// filtro anti-aliasing a "sinc con finestra", precalcolato: niente seni e coseni campione per campione
const PHASES = 64;
function kernel(fc, half) {
  const k = new Float32Array(2 * half * PHASES + 1);
  for (let i = 0; i < k.length; i++) {
    const t = i / PHASES - half;
    const x = fc * t;
    const sinc = x === 0 ? 1 : Math.sin(Math.PI * x) / (Math.PI * x);
    k[i] = fc * sinc * (0.5 + 0.5 * Math.cos((Math.PI * t) / half));
  }
  return k;
}

/** Cambia la frequenza di campionamento (per noi: da 44,1 o 48 kHz a 16 kHz) */
export function resample(x, inRate, outRate) {
  if (inRate === outRate) return Float32Array.from(x);
  const ratio = inRate / outRate;
  const n = Math.floor((x.length * outRate) / inRate);
  const out = new Float32Array(n);
  const fc = Math.min(1, outRate / inRate) * 0.92; // taglio poco sotto la metà della frequenza nuova
  const half = Math.max(8, Math.ceil(8 * Math.max(1, ratio)));
  const k = kernel(fc, half);
  for (let i = 0; i < n; i++) {
    const c = i * ratio;
    const j0 = Math.max(0, Math.ceil(c - half));
    const j1 = Math.min(x.length - 1, Math.floor(c + half));
    let acc = 0;
    let wsum = 0;
    let ki = Math.round((j0 - c + half) * PHASES);
    for (let j = j0; j <= j1; j++, ki += PHASES) {
      const w = k[ki];
      acc += x[j] * w;
      wsum += w;
    }
    out[i] = wsum ? acc / wsum : 0;
  }
  return out;
}

/** Toglie il rombo sotto i 60 Hz circa (e la componente continua) */
export function highpass(x) {
  const out = new Float32Array(x.length);
  let px = 0;
  let py = 0;
  for (let i = 0; i < x.length; i++) {
    py = x[i] - px + 0.976 * py;
    px = x[i];
    out[i] = py;
  }
  return out;
}

/** Dove sta la voce: [inizio, fine) senza il silenzio prima e dopo (null se è tutto silenzio) */
export function voiceSpan(x, rate) {
  const F = Math.round(rate * 0.02); // finestre da 20 ms
  const frames = Math.floor(x.length / F);
  const rms = new Float32Array(frames);
  let max = 0;
  for (let f = 0; f < frames; f++) {
    let s = 0;
    for (let i = f * F; i < (f + 1) * F; i++) s += x[i] * x[i];
    rms[f] = Math.sqrt(s / F);
    if (rms[f] > max) max = rms[f];
  }
  if (max < 0.004) return null;
  const thr = Math.max(0.004, max * 0.08); // mai sopra max: almeno una finestra lo supera
  let a = 0;
  while (rms[a] < thr) a++;
  let b = frames - 1;
  while (rms[b] < thr) b--;
  const pad = Math.round(rate * 0.2);
  return [Math.max(0, a * F - pad), Math.min(x.length, (b + 1) * F + pad)];
}

/** Volume portato su (picco a 0,9) senza esagerare col rumore */
export function normalize(x) {
  let peak = 0;
  for (let i = 0; i < x.length; i++) peak = Math.max(peak, Math.abs(x[i]));
  const g = peak ? Math.min(6, 0.9 / peak) : 1;
  const out = new Float32Array(x.length);
  for (let i = 0; i < x.length; i++) out[i] = x[i] * g;
  return out;
}

export function toInt16(x) {
  const out = new Int16Array(x.length);
  for (let i = 0; i < x.length; i++) out[i] = Math.round(clamp(x[i], -1, 1) * 32767);
  return out;
}

/** Il disegno del vocale: WAVE_BARS cifre da 0 a 9 */
export function waveOf(x) {
  const seg = x.length / WAVE_BARS;
  const lv = [];
  for (let b = 0; b < WAVE_BARS; b++) {
    let s = 0;
    const i0 = Math.floor(b * seg);
    const i1 = Math.max(i0 + 1, Math.floor((b + 1) * seg));
    for (let i = i0; i < i1 && i < x.length; i++) s += x[i] * x[i];
    lv.push(Math.sqrt(s / (i1 - i0)));
  }
  const max = Math.max(...lv) || 1;
  return lv.map((v) => Math.round(9 * Math.sqrt(v / max))).join('');
}

/**
 * Dalla registrazione grezza al vocale pronto da spedire:
 * { pcm: Int16Array a 16 kHz, rate, dur (secondi), wave } oppure null se non si sente niente.
 */
export function prepareVoice(raw, inRate) {
  const x = highpass(resample(raw, inRate, VOICE_RATE));
  const span = voiceSpan(x, VOICE_RATE);
  if (!span) return null;
  const v = normalize(x.subarray(span[0], span[1]));
  const pcm = toInt16(v.subarray(0, VOICE_MAX_S * VOICE_RATE));
  return { pcm, rate: VOICE_RATE, dur: pcm.length / VOICE_RATE, wave: waveOf(v) };
}

/* ───────────── base64, WAV e formato salvato ───────────── */

export function toB64(bytes) {
  let s = '';
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
  return btoa(s);
}
export function fromB64(b64) {
  const s = atob(b64);
  const out = new Uint8Array(s.length);
  for (let i = 0; i < s.length; i++) out[i] = s.charCodeAt(i);
  return out;
}

/** Il vocale come lo salva la chat: { a: ADPCM in base64, n: campioni, r: Hz } */
export const encodeVoice = (v) => ({ a: toB64(adpcmEncode(v.pcm)), n: v.pcm.length, r: v.rate });

/** Il contrario (null se il dato è rovinato o il vocale è scaduto) */
export function decodeVoice(d) {
  if (!d || typeof d.a !== 'string' || !Number.isInteger(d.n) || d.n <= 0 || !Number.isInteger(d.r) || d.r < 4000 || d.r > 48000) return null;
  let bytes;
  try {
    bytes = fromB64(d.a);
  } catch {
    return null;
  }
  if (bytes.length < Math.ceil(d.n / 2)) return null;
  return { pcm: adpcmDecode(bytes, d.n), rate: d.r };
}

/** WAV a 16 bit, mono: lo suonano tutti i browser */
export function wavBytes(pcm, rate) {
  const buf = new ArrayBuffer(44 + pcm.length * 2);
  const v = new DataView(buf);
  const tag = (o, s) => {
    for (let i = 0; i < 4; i++) v.setUint8(o + i, s.charCodeAt(i));
  };
  tag(0, 'RIFF');
  v.setUint32(4, 36 + pcm.length * 2, true);
  tag(8, 'WAVE');
  tag(12, 'fmt ');
  v.setUint32(16, 16, true);
  v.setUint16(20, 1, true); // PCM
  v.setUint16(22, 1, true); // mono
  v.setUint32(24, rate, true);
  v.setUint32(28, rate * 2, true);
  v.setUint16(32, 2, true);
  v.setUint16(34, 16, true);
  tag(36, 'data');
  v.setUint32(40, pcm.length * 2, true);
  for (let i = 0; i < pcm.length; i++) v.setInt16(44 + i * 2, pcm[i], true);
  return new Uint8Array(buf);
}

/** "0:07" */
export const voiceClock = (s) => {
  const t = Math.max(0, Math.round(s));
  return `${Math.floor(t / 60)}:${String(t % 60).padStart(2, '0')}`;
};

/* ───────────── registrare ───────────── */

export const micSupported = () =>
  typeof window !== 'undefined' && !!(navigator.mediaDevices && navigator.mediaDevices.getUserMedia) && !!(window.AudioContext || window.webkitAudioContext);

// iPhone (Safari 16.4+): mentre si registra la sessione audio è "registra e suona", poi torna normale
function audioSession(type) {
  try {
    if (navigator.audioSession) navigator.audioSession.type = type;
  } catch {
    /* non c'è: va bene così */
  }
}

/** Il messaggio da mostrare quando il microfono non parte */
export function micError(e) {
  const n = e && e.name;
  if (n === 'NotAllowedError' || n === 'SecurityError') return 'Il microfono è bloccato: permettilo nelle impostazioni del telefono (su iPhone: Impostazioni › Safari › Microfono) e riprova.';
  if (n === 'NotFoundError' || n === 'OverconstrainedError') return 'Non trovo un microfono su questo telefono.';
  if (n === 'NotReadableError') return 'Il microfono è occupato da un’altra app (una chiamata?). Chiudila e riprova.';
  return 'Non riesco ad accendere il microfono.';
}

/**
 * Accende il microfono e registra. Va chiamata dentro il tocco: iPhone fa partire l'audio solo lì.
 * onLevel(0..1) per l'indicatore, onMax() quando si arriva a VOICE_MAX_S.
 * Ritorna { ready (Promise: microfono acceso), seconds(), stop() → { raw, rate }, cancel() }.
 */
export function startRecording({ onLevel, onMax } = {}) {
  const C = window.AudioContext || window.webkitAudioContext;
  const ctx = new C();
  if (ctx.resume) quiet(ctx.resume());
  const chunks = [];
  let got = 0;
  let stream = null;
  let src = null;
  let proc = null;
  let done = false;
  let maxed = false;
  audioSession('play-and-record');

  const close = () => {
    if (done) return;
    done = true;
    try {
      if (proc) {
        proc.onaudioprocess = null;
        proc.disconnect();
      }
      if (src) src.disconnect();
    } catch {
      /* già staccati */
    }
    if (stream) stream.getTracks().forEach((t) => t.stop());
    if (ctx.close) quiet(ctx.close());
    audioSession('auto');
  };

  const ready = navigator.mediaDevices
    .getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true, channelCount: 1 } })
    .then((s) => {
      stream = s;
      if (done) {
        s.getTracks().forEach((t) => t.stop());
        throw Object.assign(new Error('annullato'), { name: 'AbortError' });
      }
      src = ctx.createMediaStreamSource(s);
      proc = ctx.createScriptProcessor(4096, 1, 1);
      const limit = VOICE_MAX_S * ctx.sampleRate;
      proc.onaudioprocess = (e) => {
        const out = e.outputBuffer.getChannelData(0);
        out.fill(0);
        if (done) return;
        const d = e.inputBuffer.getChannelData(0);
        chunks.push(new Float32Array(d));
        got += d.length;
        let s2 = 0;
        for (let i = 0; i < d.length; i += 4) s2 += d[i] * d[i];
        if (onLevel) onLevel(Math.min(1, Math.sqrt(s2 / Math.ceil(d.length / 4)) * 5));
        if (got >= limit && !maxed) {
          maxed = true;
          if (onMax) onMax();
        }
      };
      src.connect(proc);
      proc.connect(ctx.destination);
      return ctx.resume ? ctx.resume() : undefined;
    })
    .catch((e) => {
      close();
      throw e;
    });

  return {
    ready,
    seconds: () => got / ctx.sampleRate,
    stop() {
      const rate = ctx.sampleRate;
      close();
      const raw = new Float32Array(Math.min(got, VOICE_MAX_S * rate));
      let o = 0;
      for (const c of chunks) {
        if (o >= raw.length) break;
        raw.set(c.subarray(0, raw.length - o), o);
        o += c.length;
      }
      return { raw, rate };
    },
    cancel: close,
  };
}

/* ───────────── ascoltare ───────────── */

// Un solo <audio> per tutta l'app: su iPhone, una volta partito con un tocco, può poi suonare anche
// dopo l'attesa dello scaricamento.
let el = null;
let silent = null;
const urls = new Map(); // vocale → indirizzo del WAV già pronto
let ps = { id: null, state: 'idle', pos: 0, dur: 0 }; // state: idle | loading | playing | paused | error
const psubs = new Set();
function setP(patch) {
  ps = { ...ps, ...patch };
  for (const f of psubs) f();
}
export const subscribePlayer = (f) => {
  psubs.add(f);
  return () => psubs.delete(f);
};
export const playerState = () => ps;

/** play() che non lancia mai (nei browser vecchi non restituisce una Promise) */
function tryPlay(a, onFail) {
  try {
    const p = a.play();
    if (p && p.catch) p.catch(onFail);
  } catch (e) {
    onFail(e);
  }
}

function player() {
  if (el) return el;
  el = new Audio();
  el.preload = 'auto';
  el.addEventListener('timeupdate', () => ps.id && setP({ pos: el.currentTime }));
  el.addEventListener('playing', () => ps.id && setP({ state: 'playing' }));
  el.addEventListener('pause', () => ps.id && ps.state === 'playing' && !el.ended && setP({ state: 'paused' }));
  el.addEventListener('ended', () => setP({ id: null, state: 'idle', pos: 0 }));
  el.addEventListener('error', () => ps.id && ps.state !== 'loading' && setP({ state: 'error' }));
  return el;
}

/** Tiene pronto il WAV di un vocale (ad esempio quello appena registrato) */
export function keepVoice(id, pcm, rate) {
  if (urls.has(id)) return urls.get(id);
  const url = URL.createObjectURL(new Blob([wavBytes(pcm, rate)], { type: 'audio/wav' }));
  urls.set(id, url);
  if (urls.size > 24) {
    const [old, u] = urls.entries().next().value;
    if (old !== ps.id) {
      urls.delete(old);
      URL.revokeObjectURL(u);
    }
  }
  return url;
}

/**
 * Play / pausa di un vocale. load() scarica e decodifica: { pcm, rate }.
 * Va chiamata dentro il tocco (vedi sopra).
 */
export async function playVoice(id, dur, load) {
  const a = player();
  if (ps.id === id && ps.state === 'playing') {
    a.pause();
    return;
  }
  if (ps.id === id && ps.state === 'paused') {
    tryPlay(a, () => setP({ state: 'error' }));
    return;
  }
  let url = urls.get(id);
  setP({ id, state: url ? 'playing' : 'loading', pos: 0, dur });
  if (!url) {
    // si "sblocca" l'audio dentro il tocco con un attimo di silenzio, poi si scarica
    silent = silent || `data:audio/wav;base64,${toB64(wavBytes(new Int16Array(800), VOICE_RATE))}`;
    a.src = silent;
    tryPlay(a, () => {});
    try {
      const v = await load();
      if (!v) throw new Error('vuoto');
      url = keepVoice(id, v.pcm, v.rate);
    } catch {
      if (ps.id === id) setP({ state: 'error' });
      return;
    }
    if (ps.id !== id) return; // nel frattempo ha toccato un altro vocale
  }
  a.src = url;
  a.currentTime = 0;
  tryPlay(a, () => ps.id === id && setP({ state: 'error' }));
}

/** Ferma quello che sta suonando */
export function stopVoice() {
  if (el && !el.paused) el.pause();
  if (ps.id) setP({ id: null, state: 'idle', pos: 0 });
}
