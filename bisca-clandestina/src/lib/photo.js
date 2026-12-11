// Foto profilo: ritaglio quadrato e compressione nel browser.
// Una foto da 12 MP diventa un'immagine 160×160 di pochi KB, salvata dentro
// il giocatore (data URL) e sincronizzata con il resto dei dati.

export const PHOTO_SIZE = 160;
const MAX_LEN = 20000; // lunghezza massima del data URL (~15 KB)
const MAX_ZOOM = 4;

/** Carica il file scelto dal telefono in un <img> (l'orientamento EXIF lo applica il browser). */
export function loadImage(file) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file);
    const img = new Image();
    img.onload = () => {
      if (!img.naturalWidth || !img.naturalHeight) {
        URL.revokeObjectURL(url);
        reject(new Error('Immagine vuota: prova con un’altra.'));
      } else resolve({ img, url, w: img.naturalWidth, h: img.naturalHeight });
    };
    img.onerror = () => {
      URL.revokeObjectURL(url);
      reject(new Error('Non riesco a leggere questa immagine: prova con un’altra (JPG o PNG).'));
    };
    img.src = url;
  });
}

/* ---- geometria del ritaglio (funzioni pure, testate in scripts/test-logic.mjs) ----
   La vista è { base, zoom, scale, x, y }: l'immagine (w×h) è disegnata a scala `scale`
   con l'angolo in alto a sinistra in (x, y) dentro un riquadro box×box. */

/** Tiene l'immagine sempre a coprire tutto il riquadro (niente bordi vuoti). */
export function clampView(v, w, h, box) {
  return {
    ...v,
    x: Math.min(0, Math.max(box - w * v.scale, v.x)),
    y: Math.min(0, Math.max(box - h * v.scale, v.y)),
  };
}

/** Vista iniziale: l'immagine copre il riquadro; le foto verticali partono un po' più in alto (lì di solito c'è la faccia). */
export function initialView(w, h, box) {
  const base = box / Math.min(w, h);
  const v = { base, zoom: 1, scale: base, x: (box - w * base) / 2, y: (box - h * base) * (h > w ? 0.35 : 0.5) };
  return clampView(v, w, h, box);
}

/** Zoom attorno a un punto del riquadro (di default il centro): quel punto resta fermo. */
export function zoomView(v, zoom, w, h, box, cx = box / 2, cy = box / 2) {
  const z = Math.min(MAX_ZOOM, Math.max(1, zoom));
  const scale = v.base * z;
  const px = (cx - v.x) / v.scale;
  const py = (cy - v.y) / v.scale;
  return clampView({ ...v, zoom: z, scale, x: cx - px * scale, y: cy - py * scale }, w, h, box);
}

/** Il quadrato dell'immagine originale (in pixel) che si vede nel riquadro. */
export const sourceRect = (v, box) => ({ sx: -v.x / v.scale, sy: -v.y / v.scale, size: box / v.scale });

export const ZOOM_RANGE = { min: 1, max: MAX_ZOOM };

/* ---- disegno e compressione ---- */
function step(src, sx, sy, sw, sh, size) {
  const c = document.createElement('canvas');
  c.width = size;
  c.height = size;
  const ctx = c.getContext('2d');
  ctx.imageSmoothingEnabled = true;
  ctx.imageSmoothingQuality = 'high';
  ctx.fillStyle = '#17122b'; // sfondo per le PNG trasparenti
  ctx.fillRect(0, 0, size, size);
  ctx.drawImage(src, sx, sy, sw, sh, 0, 0, size, size);
  return c;
}

function encode(canvas) {
  let out = '';
  for (const q of [0.85, 0.75, 0.62, 0.5, 0.4]) {
    out = canvas.toDataURL('image/webp', q);
    // Safari non sa creare WebP: ripiega su JPEG
    if (!out.startsWith('data:image/webp')) out = canvas.toDataURL('image/jpeg', q);
    if (out.length <= MAX_LEN) break;
  }
  return out;
}

/** Ritaglia, rimpicciolisce a passi (più nitido) e comprime. Ritorna un data URL. */
export function renderPhoto(img, { sx, sy, size }, out = PHOTO_SIZE) {
  let side = Math.round(Math.min(Math.max(size, out), out * 8));
  let c = step(img, sx, sy, size, size, side);
  while (side / 2 >= out) {
    const n = Math.round(side / 2);
    c = step(c, 0, 0, side, side, n);
    side = n;
  }
  if (side !== out) c = step(c, 0, 0, side, side, out);
  return encode(c);
}
