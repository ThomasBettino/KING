// Immagine del biglietto da mandare su WhatsApp: disegnata su canvas (1080×1350, formato 4:5)
// con i colori del tema in uso e i font dell'app. Niente emoji nel disegno: ogni telefono le
// disegna a modo suo, quindi icone e semi sono tracciati a mano.
import { eur, timeShort, waUrl } from './util.js';

export const IMG_W = 1080;
export const IMG_H = 1350;

const PATHS = {
  spade: 'M12 2C8 7 3 10 3 14a4.5 4.5 0 0 0 8 2.7c-.1 2-.8 3.7-2.5 5.3h7c-1.7-1.6-2.4-3.3-2.5-5.3a4.5 4.5 0 0 0 8-2.7c0-4-5-7-9-12z',
  heart: 'M12 21s-7-4.6-9.5-9A5.5 5.5 0 0 1 12 6.5 5.5 5.5 0 0 1 21.5 12C19 16.4 12 21 12 21z',
  diamond: 'M12 2l7 10-7 10-7-10z',
  club: 'M12 2.5a4 4 0 0 0-3.4 6.1 4.2 4.2 0 1 0 2.4 7.6c-.1 2-.8 3.7-2.5 5.3h7c-1.7-1.6-2.4-3.3-2.5-5.3a4.2 4.2 0 1 0 2.4-7.6A4 4 0 0 0 12 2.5z',
  pin: 'M12 22s7-6.1 7-12a7 7 0 1 0-14 0c0 5.9 7 12 7 12zm0-9.5a2.5 2.5 0 1 1 0-5 2.5 2.5 0 0 1 0 5z',
  scissors: 'M9 6a3 3 0 1 1-6 0 3 3 0 0 1 6 0zM9 18a3 3 0 1 1-6 0 3 3 0 0 1 6 0zM8.12 8.12 12 12M20 4 8.12 15.88M14.8 14.8 20 20',
};
let path2d = null;
const P = (k) => {
  if (!path2d) path2d = Object.fromEntries(Object.entries(PATHS).map(([n, d]) => [n, new Path2D(d)]));
  return path2d[k];
};

const anton = (s) => `400 ${s}px Anton, Impact, sans-serif`;
const dm = (w, s) => `${w} ${s}px "DM Sans Variable", "DM Sans", system-ui, -apple-system, sans-serif`;
const EMOJI_FONT = '"Apple Color Emoji", "Segoe UI Emoji", "Noto Color Emoji", sans-serif';

/** Colori del tema attivo, letti dalle variabili CSS (es. "255 62 160") */
function palette() {
  const cs = getComputedStyle(document.documentElement);
  return (name, a = 1) => {
    const v = cs.getPropertyValue(`--${name}`).trim() || '128 128 128';
    return `rgba(${v.split(/\s+/).join(',')},${a})`;
  };
}

async function fontsReady() {
  try {
    await Promise.all([document.fonts.load(anton(100)), document.fonts.load(dm(800, 40)), document.fonts.load(dm(600, 40))]);
  } catch {
    /* si disegna con i font di sistema */
  }
}

function loadImage(src) {
  return new Promise((res) => {
    const img = new Image();
    img.onload = () => res(img);
    img.onerror = () => res(null);
    img.src = src;
  });
}

function roundRect(ctx, x, y, w, h, r) {
  const [tl, tr, br, bl] = Array.isArray(r) ? r : [r, r, r, r];
  ctx.beginPath();
  ctx.moveTo(x + tl, y);
  ctx.arcTo(x + w, y, x + w, y + h, tr);
  ctx.arcTo(x + w, y + h, x, y + h, br);
  ctx.arcTo(x, y + h, x, y, bl);
  ctx.arcTo(x, y, x + w, y, tl);
  ctx.closePath();
}

/** Testo con le lettere distanziate (il letter-spacing del canvas non c'è dappertutto) */
function spaced(ctx, text, x, y, sp, align = 'left') {
  const chars = [...text];
  const ws = chars.map((ch) => ctx.measureText(ch).width);
  const total = ws.reduce((a, b) => a + b, 0) + sp * Math.max(0, chars.length - 1);
  let cx = align === 'center' ? x - total / 2 : align === 'right' ? x - total : x;
  ctx.textAlign = 'left';
  chars.forEach((ch, i) => {
    ctx.fillText(ch, cx, y);
    cx += ws[i] + sp;
  });
  return total;
}

function ellipsize(ctx, text, maxW) {
  if (ctx.measureText(text).width <= maxW) return text;
  let t = text;
  while (t.length > 1 && ctx.measureText(`${t}…`).width > maxW) t = t.slice(0, -1);
  return `${t.trimEnd()}…`;
}

function wrap(ctx, text, maxW) {
  const lines = [];
  let cur = '';
  for (const w of text.split(/\s+/).filter(Boolean)) {
    const t = cur ? `${cur} ${w}` : w;
    if (!cur || ctx.measureText(t).width <= maxW) cur = t;
    else {
      lines.push(cur);
      cur = w;
    }
  }
  if (cur) lines.push(cur);
  return lines;
}

/** Il titolo più grande possibile in massimo 2 righe */
function fitTitle(ctx, text, maxW) {
  for (let s = 116; s >= 64; s -= 4) {
    ctx.font = anton(s);
    const lines = wrap(ctx, text, maxW);
    if (lines.length <= 2 && lines.every((l) => ctx.measureText(l).width <= maxW)) return { size: s, lines };
  }
  ctx.font = anton(64);
  const lines = wrap(ctx, text, maxW);
  return { size: 64, lines: [lines[0], ellipsize(ctx, lines.slice(1).join(' '), maxW)].filter(Boolean) };
}

const cap = (ctx, font, sample = 'H') => {
  ctx.font = font;
  return ctx.measureText(sample).actualBoundingBoxAscent || 0;
};

function glow(ctx, x, y, r, color, colorOut) {
  const g = ctx.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, color);
  g.addColorStop(1, colorOut);
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, IMG_W, IMG_H);
}

function suitsPattern(ctx) {
  const tile = 270;
  const items = [['spade', 30, 34, -12, 2.1], ['heart', 170, 20, 10, 1.8], ['diamond', 178, 160, -8, 2], ['club', 40, 172, 14, 1.8]];
  ctx.save();
  ctx.fillStyle = 'rgba(255,255,255,0.045)';
  for (let y = -60; y < IMG_H; y += tile) {
    for (let x = -60; x < IMG_W; x += tile) {
      for (const [k, dx, dy, rot, s] of items) {
        ctx.save();
        ctx.translate(x + dx, y + dy);
        ctx.rotate((rot * Math.PI) / 180);
        ctx.scale(s, s);
        ctx.fill(P(k));
        ctx.restore();
      }
    }
  }
  ctx.restore();
}

function icon(ctx, k, x, y, size, { fill = true, color = '#fff', line = 2 } = {}) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(size / 24, size / 24);
  if (fill) {
    ctx.fillStyle = color;
    ctx.fill(P(k), 'evenodd');
  } else {
    ctx.strokeStyle = color;
    ctx.lineWidth = line;
    ctx.lineCap = 'round';
    ctx.lineJoin = 'round';
    ctx.stroke(P(k));
  }
  ctx.restore();
}

/** Codice a barre finto, sempre uguale per la stessa serata */
function barcode(ctx, x, y, w, h, seed, color) {
  let s = 7;
  for (const ch of String(seed)) s = (s * 31 + ch.charCodeAt(0)) >>> 0;
  const rnd = () => (s = (s * 1664525 + 1013904223) >>> 0) / 4294967296;
  ctx.fillStyle = color;
  let cx = x;
  for (;;) {
    const bw = 3 + Math.floor(rnd() * 3) * 3;
    if (cx + bw > x + w) break;
    ctx.fillRect(cx, y, bw, h);
    cx += bw + 4 + Math.floor(rnd() * 3) * 3;
  }
}

function avatar(ctx, p, img, cx, cy, r, c) {
  ctx.save();
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, Math.PI * 2);
  ctx.closePath();
  if (img) {
    ctx.clip();
    const s = Math.min(img.width, img.height);
    ctx.drawImage(img, (img.width - s) / 2, (img.height - s) / 2, s, s, cx - r, cy - r, r * 2, r * 2);
  } else {
    const g = ctx.createLinearGradient(cx - r, cy - r, cx + r, cy + r);
    g.addColorStop(0, c('brand-500'));
    g.addColorStop(1, c('brand-800'));
    ctx.fillStyle = g;
    ctx.fill();
    ctx.font = `${Math.round(r * 1.1)}px ${EMOJI_FONT}`;
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillStyle = '#fff';
    ctx.fillText(p?.emoji || '🃏', cx, cy + r * 0.06);
    ctx.textBaseline = 'alphabetic';
  }
  ctx.restore();
  ctx.save();
  ctx.beginPath();
  ctx.arc(cx, cy, r, 0, Math.PI * 2);
  ctx.lineWidth = 4;
  ctx.strokeStyle = 'rgba(255,255,255,0.55)';
  ctx.stroke();
  ctx.restore();
}

/**
 * Disegna il biglietto della serata e restituisce l'immagine (Blob JPEG).
 * night: la prossima serata; host: giocatore che ospita (o null); nightNo: numero della serata.
 */
export async function renderTicketImage({ night, host, nightNo }) {
  await fontsReady();
  const c = palette();
  const hostImg = host?.photo ? await loadImage(host.photo) : null;
  const d = new Date(night.date);

  const cv = document.createElement('canvas');
  cv.width = IMG_W;
  cv.height = IMG_H;
  const ctx = cv.getContext('2d');

  // misure: il biglietto è alto quanto serve e sta al centro dell'immagine
  const TW = 900;
  const TX = (IMG_W - TW) / 2;
  const PX = 66;
  const L = TX + PX;
  const RR = TX + TW - PX;
  const CW = RR - L;
  const title = (night.title || 'Serata di poker').toUpperCase();
  const tt = fitTitle(ctx, title, CW);
  const titleCap = cap(ctx, anton(tt.size));
  const titleH = titleCap + (tt.lines.length - 1) * tt.size * 0.98;
  const DAY = 250;
  const dayCap = cap(ctx, anton(DAY), '0123456789');
  const monthCap = cap(ctx, anton(92));
  const PILL = 104;
  const dateH = Math.max(dayCap, monthCap + 50 + 22 + PILL);
  const BOX = 136;
  const hasAddr = !!(night.address || '').trim();
  const MH = 96 + 48 + 40 + titleH + 50 + dateH + 44 + BOX + (hasAddr ? 72 : 0) + 58;
  const SH = 250;
  const TY = Math.max(40, Math.round((IMG_H - MH - SH - 64) / 2));
  const SY = TY + MH;

  // sfondo
  ctx.fillStyle = c('ink-950');
  ctx.fillRect(0, 0, IMG_W, IMG_H);
  glow(ctx, 0, 0, 980, c('hero-a', 0.55), c('hero-a', 0));
  glow(ctx, IMG_W, IMG_H, 1050, c('brand-600', 0.6), c('brand-600', 0));
  glow(ctx, IMG_W * 0.92, IMG_H * 0.1, 560, c('alt-500', 0.18), c('alt-500', 0));
  suitsPattern(ctx);

  // il biglietto, su un foglio a parte per ritagliare le tacche e dargli l'ombra
  const tk = document.createElement('canvas');
  tk.width = IMG_W;
  tk.height = IMG_H;
  const t = tk.getContext('2d');
  const R = 54;

  // parte alta
  roundRect(t, TX, TY, TW, MH, [R, R, 0, 0]);
  const g = t.createLinearGradient(TX, TY, TX + TW, TY + MH);
  g.addColorStop(0, c('hero-a'));
  g.addColorStop(1, c('hero-b'));
  t.fillStyle = g;
  t.fill();
  t.save();
  roundRect(t, TX, TY, TW, MH, [R, R, 0, 0]);
  t.clip();
  const shine = t.createRadialGradient(TX + TW, TY, 0, TX + TW, TY, 820);
  shine.addColorStop(0, 'rgba(255,255,255,0.22)');
  shine.addColorStop(0.6, 'rgba(255,255,255,0)');
  t.fillStyle = shine;
  t.fillRect(TX, TY, TW, MH);
  t.globalAlpha = 0.08;
  icon(t, 'spade', TX + TW - 330, TY + MH - 330, 420);
  t.restore();

  // matrice (parte bassa)
  roundRect(t, TX, SY, TW, SH, [0, 0, R, R]);
  const g2 = t.createLinearGradient(0, SY, 0, SY + SH);
  g2.addColorStop(0, c('ink-700'));
  g2.addColorStop(1, c('ink-800'));
  t.fillStyle = g2;
  t.fill();

  // tacche ai lati e perforazione
  t.save();
  t.globalCompositeOperation = 'destination-out';
  t.beginPath();
  t.arc(TX, SY, 32, 0, Math.PI * 2);
  t.moveTo(TX + TW + 32, SY);
  t.arc(TX + TW, SY, 32, 0, Math.PI * 2);
  t.fill();
  t.restore();
  t.save();
  t.setLineDash([18, 14]);
  t.lineWidth = 4;
  t.strokeStyle = 'rgba(255,255,255,0.3)';
  t.beginPath();
  t.moveTo(TX + 56, SY);
  t.lineTo(TX + TW - 56, SY);
  t.stroke();
  t.restore();

  // ---- contenuto della parte alta ----
  t.fillStyle = '#fff';
  t.textBaseline = 'alphabetic';
  let y = TY + 96;
  icon(t, 'spade', L - 2, y - 44, 48);
  t.font = anton(48);
  spaced(t, 'I LUDOPATICI', L + 58, y, 5);
  t.font = dm(800, 27);
  t.fillStyle = 'rgba(255,255,255,0.82)';
  spaced(t, `SERATA N° ${nightNo}`, RR, y - 8, 4, 'right');
  y += 48;
  t.font = dm(800, 25);
  t.fillStyle = 'rgba(255,255,255,0.72)';
  spaced(t, 'BIGLIETTO D’INGRESSO', L, y, 9);

  // titolo
  y += 40 + titleCap;
  t.font = anton(tt.size);
  t.fillStyle = '#fff';
  t.save();
  t.shadowColor = 'rgba(0,0,0,0.2)';
  t.shadowOffsetY = 5;
  tt.lines.forEach((line, i) => t.fillText(line, L, y + i * tt.size * 0.98));
  t.restore();
  y += (tt.lines.length - 1) * tt.size * 0.98;

  // data e ora
  const top = y + 50;
  t.font = anton(DAY);
  const day = String(d.getDate());
  t.save();
  t.shadowColor = 'rgba(0,0,0,0.2)';
  t.shadowOffsetY = 8;
  t.fillText(day, L - 4, top + dayCap);
  t.restore();
  const mx = L + t.measureText(day).width + 34;
  t.font = anton(92);
  t.fillText(d.toLocaleDateString('it-IT', { month: 'long' }).toUpperCase(), mx, top + monthCap);
  t.font = dm(800, 32);
  t.fillStyle = 'rgba(255,255,255,0.85)';
  spaced(t, d.toLocaleDateString('it-IT', { weekday: 'long' }).toUpperCase(), mx + 2, top + monthCap + 50, 6);
  const timeTxt = timeShort(night.date);
  t.font = anton(84);
  const tw = t.measureText(timeTxt).width;
  const py = top + monthCap + 50 + 22;
  roundRect(t, mx, py, tw + 52, PILL, 28);
  t.fillStyle = 'rgba(0,0,0,0.3)';
  t.fill();
  t.fillStyle = '#fff';
  t.fillText(timeTxt, mx + 26, py + (PILL + cap(t, anton(84), '0')) / 2);
  y = top + dateH;

  // dettagli: chi ospita e buy-in
  y += 44;
  const bw = (CW - 24) / 2;
  const boxes = [L, L + bw + 24];
  boxes.forEach((bx) => {
    roundRect(t, bx, y, bw, BOX, 32);
    t.fillStyle = 'rgba(0,0,0,0.22)';
    t.fill();
  });
  t.font = dm(800, 22);
  t.fillStyle = 'rgba(255,255,255,0.72)';
  spaced(t, 'A CASA DI', boxes[0] + 28, y + 42, 5);
  spaced(t, 'BUY-IN', boxes[1] + 28, y + 42, 5);
  if (host) {
    avatar(t, host, hostImg, boxes[0] + 28 + 30, y + 92, 30, c);
    t.font = dm(800, 40);
    t.fillStyle = '#fff';
    t.fillText(ellipsize(t, host.name, bw - 28 - 60 - 16 - 24), boxes[0] + 28 + 60 + 16, y + 106);
  } else {
    t.font = dm(800, 38);
    t.fillStyle = '#fff';
    t.fillText('Da decidere', boxes[0] + 28, y + 106);
  }
  t.font = anton(66);
  t.fillStyle = '#fff';
  const buy = eur(night.buyIn);
  t.fillText(buy, boxes[1] + 28, y + 112);
  const bx2 = boxes[1] + 28 + t.measureText(buy).width + 16;
  t.font = dm(700, 26);
  t.fillStyle = 'rgba(255,255,255,0.78)';
  t.fillText(ellipsize(t, night.rebuyAllowed ? `rebuy ${eur(night.rebuyCost)}` : 'niente rebuy', boxes[1] + bw - bx2 - 20), bx2, y + 106);
  y += BOX;

  if (hasAddr) {
    y += 72;
    icon(t, 'pin', L - 2, y - 34, 40, { color: 'rgba(255,255,255,0.92)' });
    t.font = dm(600, 34);
    t.fillStyle = 'rgba(255,255,255,0.92)';
    t.fillText(ellipsize(t, night.address.trim(), CW - 52), L + 50, y);
  }

  // ---- matrice ----
  icon(t, 'scissors', L - 2, SY + 46, 34, { fill: false, color: c('alt-300'), line: 2.2 });
  t.font = dm(800, 24);
  t.fillStyle = c('alt-300');
  spaced(t, 'STRAPPALO ALL’INGRESSO', L + 46, SY + 73, 5);
  t.font = dm(600, 30);
  t.fillStyle = 'rgba(255,255,255,0.85)';
  t.fillText('Conferma nell’app:', L, SY + 128);
  t.font = anton(66);
  t.fillStyle = c('ok-300');
  t.fillText('CI SONO', L, SY + 206);
  let ax = L + t.measureText('CI SONO').width + 18;
  t.fillStyle = 'rgba(255,255,255,0.45)';
  t.fillText('/', ax, SY + 206);
  ax += t.measureText('/').width + 18;
  t.fillStyle = c('hot-400');
  t.fillText('PACCO', ax, SY + 206);
  barcode(t, RR - 250, SY + 52, 250, 112, `${night.id}${night.date}`, 'rgba(255,255,255,0.88)');
  t.font = dm(800, 21);
  t.fillStyle = 'rgba(255,255,255,0.65)';
  spaced(t, 'VALE 1 INGRESSO', RR, SY + 206, 5, 'right');

  // il biglietto sullo sfondo, con l'ombra colorata
  ctx.save();
  ctx.shadowColor = c('hero-a', 0.5);
  ctx.shadowBlur = 90;
  ctx.shadowOffsetY = 34;
  ctx.drawImage(tk, 0, 0);
  ctx.restore();

  // sotto il biglietto
  ctx.font = dm(600, 30);
  ctx.fillStyle = c('fg-300', 0.9);
  ctx.textAlign = 'center';
  ctx.fillText('Il tuo biglietto personale ti aspetta nell’app', IMG_W / 2, Math.min(IMG_H - 28, SY + SH + 62));

  return new Promise((res, rej) => cv.toBlob((b) => (b ? res(b) : rej(new Error('Immagine non creata'))), 'image/jpeg', 0.92));
}

/** Nome del file: biglietto-torneo-di-natale-2026-12-18.jpg */
export function ticketFileName(night) {
  const slug = (night.title || 'serata')
    .toLowerCase()
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '')
    .slice(0, 40);
  const d = new Date(night.date);
  const ymd = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  return `biglietto-${slug || 'serata'}-${ymd}.jpg`;
}

export function downloadBlob(blob, name) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = name;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}

/**
 * Manda il biglietto: sul telefono apre la condivisione (si sceglie WhatsApp e il gruppo).
 * Dove non si possono condividere immagini (computer) scarica l'immagine e apre WhatsApp con il testo.
 * Va chiamata direttamente dal tocco sul pulsante, senza attese prima.
 * Risolve con 'shared' | 'cancelled' | 'fallback'.
 */
export function shareTicket(blob, text, name) {
  let file = null;
  try {
    file = new File([blob], name, { type: blob.type || 'image/jpeg' });
  } catch {
    file = null;
  }
  if (file && navigator.canShare && navigator.canShare({ files: [file] })) {
    return navigator.share({ files: [file], text }).then(
      () => 'shared',
      (e) => (e && e.name === 'AbortError' ? 'cancelled' : Promise.reject(e))
    );
  }
  downloadBlob(blob, name);
  window.open(waUrl(text), '_blank', 'noopener');
  return Promise.resolve('fallback');
}
