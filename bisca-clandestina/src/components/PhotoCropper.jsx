import { useEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { ZoomIn, ZoomOut, Check, X, Move } from 'lucide-react';
import { loadImage, initialView, clampView, zoomView, sourceRect, renderPhoto, ZOOM_RANGE } from '../lib/photo.js';

const dist = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);

/**
 * Schermata a tutto schermo per sistemare la foto scelta dal telefono:
 * si trascina per spostarla, si pizzica (o si usa la barra) per ingrandirla.
 */
export default function PhotoCropper({ file, onDone, onCancel }) {
  const [box] = useState(() => Math.max(200, Math.min(300, window.innerWidth - 56)));
  const [pic, setPic] = useState(null); // { img, url, w, h }
  const [view, setView] = useState(null);
  const [error, setError] = useState('');
  const pts = useRef(new Map());
  const pinch = useRef(null);
  const boxRef = useRef(null);

  useEffect(() => {
    let alive = true;
    let url = null;
    loadImage(file)
      .then((p) => {
        url = p.url;
        if (!alive) return URL.revokeObjectURL(url);
        setPic(p);
        setView(initialView(p.w, p.h, box));
      })
      .catch((e) => alive && setError(e.message));
    return () => {
      alive = false;
      if (url) URL.revokeObjectURL(url);
    };
  }, [file, box]);

  // Esc chiude solo questa schermata, non il pannello che c'è sotto
  useEffect(() => {
    const esc = (e) => {
      if (e.key !== 'Escape') return;
      e.stopPropagation();
      onCancel();
    };
    window.addEventListener('keydown', esc, true);
    return () => window.removeEventListener('keydown', esc, true);
  }, [onCancel]);

  const zoomTo = (z, cx, cy) => setView((v) => zoomView(v, z, pic.w, pic.h, box, cx, cy));

  const down = (e) => {
    if (!view) return;
    e.currentTarget.setPointerCapture?.(e.pointerId);
    pts.current.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pts.current.size === 2) {
      const [a, b] = [...pts.current.values()];
      pinch.current = { d: dist(a, b) || 1, zoom: view.zoom };
    }
  };
  const move = (e) => {
    const p = pts.current.get(e.pointerId);
    if (!p || !view) return;
    const q = { x: e.clientX, y: e.clientY };
    pts.current.set(e.pointerId, q);
    if (pts.current.size === 1) {
      setView((v) => clampView({ ...v, x: v.x + q.x - p.x, y: v.y + q.y - p.y }, pic.w, pic.h, box));
    } else if (pts.current.size === 2 && pinch.current) {
      const [a, b] = [...pts.current.values()];
      const r = boxRef.current.getBoundingClientRect();
      zoomTo((pinch.current.zoom * dist(a, b)) / pinch.current.d, (a.x + b.x) / 2 - r.left, (a.y + b.y) / 2 - r.top);
    }
  };
  const up = (e) => {
    pts.current.delete(e.pointerId);
    if (pts.current.size < 2) pinch.current = null;
  };
  const wheel = (e) => {
    if (!view) return;
    const r = boxRef.current.getBoundingClientRect();
    zoomTo(view.zoom * (e.deltaY < 0 ? 1.12 : 1 / 1.12), e.clientX - r.left, e.clientY - r.top);
  };

  const save = () => {
    try {
      onDone(renderPhoto(pic.img, sourceRect(view, box)));
    } catch {
      setError('Non riesco a usare questa immagine: prova con un’altra.');
    }
  };

  // portal sul body: resta a tutto schermo anche se aperto da dentro un pannello animato
  return createPortal(
    <div className="fixed inset-0 z-[70] flex flex-col items-center justify-center bg-ink-950/95 px-6 backdrop-blur-xl" role="dialog" aria-modal="true" aria-label="Sistema la foto">
      <h2 className="font-display text-3xl uppercase tracking-wide text-gradient">Sistema la foto</h2>
      <p className="mt-1 flex items-center gap-1.5 text-center text-sm text-stone-400">
        <Move size={14} className="shrink-0" /> Trascina per spostarla, pizzica per ingrandirla
      </p>

      <div
        ref={boxRef}
        className="relative mt-5 touch-none select-none overflow-hidden rounded-[28px] bg-black/60 ring-1 ring-white/10"
        style={{ width: box, height: box }}
        onPointerDown={down}
        onPointerMove={move}
        onPointerUp={up}
        onPointerCancel={up}
        onWheel={wheel}
        role="img"
        aria-label="Anteprima della foto"
      >
        {pic && view && (
          <img
            src={pic.url}
            alt=""
            draggable={false}
            className="pointer-events-none absolute left-0 top-0 max-w-none"
            style={{ width: pic.w * view.scale, height: pic.h * view.scale, transform: `translate3d(${view.x}px, ${view.y}px, 0)` }}
          />
        )}
        {/* cerchio: è così che si vedrà la foto nell'app */}
        <div className="pointer-events-none absolute inset-0 rounded-full shadow-[0_0_0_9999px_rgb(0_0_0/0.55)] ring-2 ring-white/80" />
        {!pic && !error && <div className="absolute inset-0 flex items-center justify-center text-sm text-stone-400">Carico la foto…</div>}
      </div>

      {error ? (
        <p className="mt-4 max-w-xs text-center text-sm font-bold text-hot-400">{error}</p>
      ) : (
        <label className="mt-5 flex w-full max-w-[300px] items-center gap-3 text-stone-400">
          <ZoomOut size={18} className="shrink-0" />
          <input
            type="range"
            min={ZOOM_RANGE.min}
            max={ZOOM_RANGE.max}
            step="0.01"
            value={view ? view.zoom : 1}
            disabled={!view}
            onChange={(e) => zoomTo(Number(e.target.value))}
            className="w-full accent-accent-500"
            aria-label="Ingrandimento"
          />
          <ZoomIn size={18} className="shrink-0" />
        </label>
      )}

      <div className="mt-6 grid w-full max-w-[300px] gap-2">
        <button type="button" className="btn-accent w-full !py-3.5" onClick={save} disabled={!view || !!error}><Check size={16} /> Usa questa foto</button>
        <button type="button" className="btn-ghost w-full" onClick={onCancel}><X size={16} /> Annulla</button>
      </div>
    </div>,
    document.body
  );
}
