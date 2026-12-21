/**
 * Geometria del tavolo verde, in pixel: dipende da quanto è grande lo schermo e da quanti siamo.
 * Il tavolo è uno "stadio" (due lati dritti e due semicerchi). Io sto in basso, fuori dal tavolo
 * (le mie carte sono nel pannello sotto); gli altri si siedono lungo il bordo.
 */

export const SEAT_W = 80; // un posto: avatar + targhetta col nome
export const SEAT_H = 96; // etichetta della mossa + avatar + targhetta
export const CHIP_W = 90; // fiches puntate a grandezza piena (pila di fiches + importo)
export const CHIP_H = 31;
const CHIP_FULL_UP_TO = 4; // fino a 4 persone al tavolo le fiches puntate restano a grandezza piena
const CHIP_STEP = 0.1; // poi si rimpiccioliscono del 10% per ogni persona in più (mai sotto il 70%)
export const DRINK = 44; // la mia bibita sul tavolo
const GAP = 3; // spazio tra le carte in tavola
const POT_H = 32; // scritta del piatto sopra le carte (riga + margine)

export const box = (x, y, w, h) => ({ x1: x - w / 2, x2: x + w / 2, y1: y - h / 2, y2: y + h / 2 });
export const overlap = (a, b) => a.x1 < b.x2 && b.x1 < a.x2 && a.y1 < b.y2 && b.y1 < a.y2;

/** Angoli dei posti in gradi: 0 = in basso (io), poi in senso orario verso sinistra, come gira il gioco */
export function seatAngles(k, spectator = false) {
  if (spectator || k > 4) return Array.from({ length: k }, (_, i) => (i * 360) / k);
  // in pochi: gli altri stanno nella parte alta del tavolo, non schiacciati ai lati delle carte
  const step = k === 3 ? 75 : k === 4 ? 55 : 180;
  return Array.from({ length: k }, (_, i) => (i ? 180 + (i - k / 2) * step : 0));
}

/** Punto della pista (stadio di semiassi a, b centrato nell'origine) nella direzione th */
export function onTrack(th, a, b) {
  const r = (th * Math.PI) / 180;
  const dx = -Math.sin(r);
  const dy = Math.cos(r);
  // u: componente sull'asse corto, v: su quello lungo
  const [u, v, A, B] = b >= a ? [dx, dy, a, b] : [dy, dx, b, a];
  const s = B - A; // metà del tratto dritto
  let t;
  if (Math.abs(u) > 1e-9 && Math.abs((A / Math.abs(u)) * v) <= s) t = A / Math.abs(u);
  else {
    const o = v >= 0 ? s : -s; // centro del semicerchio
    const dc = v * o;
    t = dc + Math.sqrt(dc * dc - o * o + A * A);
  }
  return { x: t * dx, y: t * dy };
}

/**
 * Tutto quello che serve per disegnare il tavolo in uno spazio W×H con k persone.
 * Le posizioni sono indicizzate per "pos": 0 = io (o il primo, se sto solo guardando), poi in senso orario.
 */
export function tableLayout(W, H, k, { spectator = false } = {}) {
  const sc = Math.max(0.7, Math.min(1, H / 520, W / 370)); // posti più piccoli sugli schermi bassi
  const sw = SEAT_W * sc;
  const sh = SEAT_H * sc;
  // le fiches puntate: grandi quando c'è spazio, più piccole sugli schermi bassi o col tavolo pieno
  const chipScale = Math.max(0.7, Math.min(sc, 1 - Math.max(0, k - CHIP_FULL_UP_TO) * CHIP_STEP));
  const chipW = Math.round(CHIP_W * chipScale);
  const chipH = Math.round(CHIP_H * chipScale);
  const cx = W / 2;
  const cy = H / 2;

  const mx = Math.round(Math.min(28, W * 0.06));
  const felt = { x: mx, y: 8, w: W - 2 * mx, h: H - 16 };

  // i posti, lungo una pista un po' dentro al bordo dello schermo
  const a = W / 2 - sw / 2 - 4;
  const b = H / 2 - sh / 2 - 2;
  const seats = seatAngles(k, spectator).map((th) => {
    const p = onTrack(th, a, b);
    return { x: Math.round(cx + p.x), y: Math.round(cy + p.y) };
  });
  const shown = seats.map((_, i) => spectator || i > 0); // il mio posto non si disegna sul tavolo
  const seatBox = seats.map((p) => box(p.x, p.y, sw, sh));

  // carte in tavola: larghe quanto lasciano i posti che stanno alla loro altezza
  const boardY = Math.round(cy - 12);
  const sizeFor = (cw) => {
    const card = [cw, Math.round(cw * 1.4)];
    const top = boardY - card[1] / 2;
    let half = W / 2 - 10;
    let potHalf = 100;
    seatBox.forEach((sb, i) => {
      if (!shown[i]) return;
      const inner = seats[i].x < cx ? cx - sb.x2 - 8 : seats[i].x > cx ? sb.x1 - cx - 8 : 0;
      if (sb.y2 > top - 5 && sb.y1 < top + card[1] + 5) half = Math.min(half, inner);
      if (sb.y2 > top - POT_H && sb.y1 < top - 5) potHalf = Math.min(potHalf, inner);
    });
    return { card, top, half, potHalf };
  };
  let cw = 46;
  for (let n = 0; n < 3; n++) cw = Math.max(28, Math.min(46, Math.floor((2 * sizeFor(cw).half - 4 * GAP) / 5)));
  const { card, top, potHalf } = sizeFor(cw);
  const boardW = 5 * cw + 4 * GAP;
  const potW = Math.max(110, Math.min(2 * potHalf, boardW + 10)); // la scritta del piatto non deve toccare i posti
  // da lasciare libero: le carte in tavola e, sopra, la scritta del piatto
  const zones = [
    { x1: cx - boardW / 2 - 5, x2: cx + boardW / 2 + 5, y1: top - 5, y2: top + card[1] + 5 },
    { x1: cx - potW / 2, x2: cx + potW / 2, y1: top - POT_H, y2: top - 5 },
  ];
  const onZone = (bx) => zones.some((z) => overlap(bx, z));

  // dove vanno le fiches puntate: verso il centro, fuori dal posto, dalle carte e dagli altri posti
  const chips = [];
  const fits = (c) => {
    const bx = box(c.x, c.y, chipW, chipH);
    if (bx.x1 < 2 || bx.x2 > W - 2 || bx.y1 < 0 || bx.y2 > H) return false;
    if (onZone(bx)) return false;
    if (chips.some((o) => o && overlap(bx, box(o.x, o.y, chipW, chipH)))) return false;
    return seatBox.every((sb, j) => !shown[j] || !overlap(bx, sb));
  };
  const area = (a, b) => Math.max(0, Math.min(a.x2, b.x2) - Math.max(a.x1, b.x1)) * Math.max(0, Math.min(a.y2, b.y2) - Math.max(a.y1, b.y1));
  const badness = (c) => {
    const bx = box(c.x, c.y, chipW, chipH);
    const clip = { x1: 2, x2: W - 2, y1: 0, y2: H };
    return (
      chipW * chipH - area(bx, clip) +
      zones.reduce((t, z) => t + 2 * area(bx, z), 0) +
      seatBox.reduce((t, sb, j) => t + (shown[j] ? area(bx, sb) : 0), 0) +
      chips.reduce((t, o) => t + (o ? area(bx, box(o.x, o.y, chipW, chipH)) : 0), 0)
    );
  };
  seats.forEach((S, i) => {
    if (!shown[i]) {
      chips[i] = { x: cx, y: Math.round(H - 14 - chipH / 2) }; // la mia puntata: davanti a me, sopra il pannello
      return;
    }
    const dx = cx - S.x;
    const dy = boardY - S.y;
    const len = Math.hypot(dx, dy) || 1;
    const ux = dx / len;
    const uy = dy / len;
    const ox = (sw + chipW) / 2 + 4;
    const oy = (sh + chipH) / 2 + 4;
    const L = Math.min(Math.abs(ux) > 1e-6 ? ox / Math.abs(ux) : Infinity, Math.abs(uy) > 1e-6 ? oy / Math.abs(uy) : Infinity);
    const sx = Math.sign(dx) || 1;
    const sy = Math.sign(dy) || 1;
    const cands = [
      { x: S.x + L * ux, y: S.y + L * uy }, // verso il centro del tavolo
      { x: S.x + sx * ox, y: S.y + sy * (sh / 2 - chipH / 2) }, // di fianco, dalla parte delle carte
      { x: S.x + sx * ox, y: S.y }, // di fianco
      { x: S.x, y: S.y + sy * oy }, // sopra o sotto
      { x: S.x + sx * ox, y: S.y - sy * (sh / 2 - chipH / 2) },
    ].map((c) => ({
      // dentro lo schermo anche col tavolo stretto
      x: Math.round(Math.min(W - chipW / 2 - 2, Math.max(chipW / 2 + 2, c.x))),
      y: Math.round(Math.min(H - chipH / 2, Math.max(chipH / 2, c.y))),
    }));
    chips[i] = cands.find(fits) || cands.reduce((best, c) => (badness(c) < badness(best) ? c : best));
  });

  // il risultato della mano, sotto le carte: largo quanto lasciano i posti ai lati
  const bTop = boardY + card[1] / 2 + 8;
  const band = { x1: 0, x2: W, y1: bTop, y2: bTop + 60 };
  let half = Math.min(170, W / 2 - 12);
  seatBox.forEach((sb, i) => {
    if (!shown[i] || !overlap(sb, band)) return;
    const room = seats[i].x < cx ? cx - sb.x2 - 6 : seats[i].x > cx ? sb.x1 - cx - 6 : 0;
    half = Math.min(half, room);
  });
  const bannerW = Math.max(130, Math.floor(half * 2));

  // la mia bibita: sul panno davanti a me, accanto alle mie fiches, lontano da posti, fiches e carte
  let myDrink = null;
  // se non c'è posto (tanti giocatori su uno schermo piccolo) si prova un bicchiere più piccolo
  for (const f of spectator ? [] : [1, 0.8, 0.66]) {
    if (myDrink) break;
    const size = Math.round(DRINK * sc * f);
    const fr = Math.min(felt.w, felt.h) / 2; // raggio delle curve del tavolo
    const fx = felt.x + felt.w / 2;
    const fy = felt.y + felt.h / 2;
    const inFelt = (x, y) => Math.hypot(Math.max(Math.abs(x - fx) - (felt.w / 2 - fr), 0), Math.max(Math.abs(y - fy) - (felt.h / 2 - fr), 0)) <= fr - 6;
    const banner = { x1: cx - bannerW / 2, x2: cx + bannerW / 2, y1: bTop, y2: bTop + 60 };
    const free = (bx) =>
      !onZone(bx) &&
      !overlap(bx, banner) &&
      seatBox.every((sb, j) => !shown[j] || !overlap(bx, sb)) &&
      chips.every((c) => !overlap(bx, box(c.x, c.y, chipW, chipH)));
    for (let dx = chipW / 2 + 6 + size / 2; dx < W / 2 && !myDrink; dx += 6) {
      for (const side of [-1, 1]) {
        const x = Math.round(cx + side * dx);
        const fits = (y) => {
          const bx = box(x, y, size, size);
          return inFelt(bx.x1, bx.y1) && inFelt(bx.x2, bx.y1) && inFelt(bx.x1, bx.y2) && inFelt(bx.x2, bx.y2);
        };
        let y = Math.round(H - size / 2 - 8);
        while (y > boardY && !fits(y)) y -= 2; // il più in basso possibile restando sul panno
        for (const yy of [y, y - 10, y - 20]) {
          if (yy > boardY && fits(yy) && free(box(x, yy, size, size))) {
            myDrink = { x, y: yy, size };
            break;
          }
        }
        if (myDrink) break;
      }
    }
  }

  return { W, H, sc, sw, sh, chipScale, chipW, chipH, felt, card, boardW, boardY, potW, zones, onZone, seats, shown, seatBox, chips, myDrink, bannerTop: bTop, bannerW, markY: Math.round(boardY + (H - boardY) * 0.5) };
}
