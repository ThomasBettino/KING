import { useCallback, useEffect, useRef, useState } from 'react';
import { X, ChevronLeft, ChevronRight, Navigation, Megaphone, Pencil, Trophy, Camera, Settings as Cog, Scissors, ChevronsDown, Ticket as TicketIcon } from 'lucide-react';

/* Piccole "finte schermate" per mostrare dove toccare */
const Mock = ({ children, className = '' }) => (
  <div className={`mx-auto w-full max-w-[300px] rounded-3xl border border-white/10 bg-ink-900/80 p-3 shadow-xl shadow-black/50 ${className}`}>{children}</div>
);
const Dot = ({ children, hot = false }) => (
  <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full text-base ${hot ? 'animate-pulse bg-accent-500/30 ring-2 ring-accent-400' : 'bg-white/10'}`}>{children}</span>
);
const Row = ({ left, right }) => (
  <div className="flex items-center justify-between gap-2 rounded-2xl bg-black/30 px-3 py-2 text-sm font-bold">
    <span className="truncate">{left}</span>
    {right}
  </div>
);

const SLIDES = [
  {
    title: 'Benvenuto, ludopatico',
    text: 'Qui si organizzano le serate di poker: si conferma chi c’è, si decide chi porta cosa e si tiene il conto di chi vince… e di chi paga.',
    demo: (
      <div className="flex flex-col items-center">
        <span className="flex h-24 w-24 items-center justify-center rounded-full bg-gradient-to-br from-accent-400 to-brand-600 text-5xl text-white shadow-2xl shadow-accent-500/50">♠</span>
        <div className="mt-4 font-display text-4xl uppercase tracking-wide">
          I <span className="text-gradient">Ludopatici</span>
        </div>
      </div>
    ),
  },
  {
    title: '1 · Il tuo profilo',
    text: 'La prima volta l’app ti chiede nome e foto. Per cambiarli tocca la tua faccina in alto a destra: lì puoi anche scegliere un’emoji. Se usi il telefono di un altro, tocca «Non sei tu?».',
    nameCta: true,
    demo: (
      <Mock className="space-y-3">
        <div className="flex items-center justify-between">
          <span className="font-display text-lg uppercase">♠ I Ludopatici</span>
          <div className="flex gap-1.5">
            <Dot hot>😎</Dot>
            <Dot><Cog size={15} /></Dot>
          </div>
        </div>
        <div className="flex items-center gap-3 rounded-2xl bg-black/30 p-3">
          <span className="relative flex h-14 w-14 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-brand-500 to-brand-800 text-3xl">
            😎
            <span className="absolute -bottom-1 -right-1 flex h-6 w-6 items-center justify-center rounded-full bg-accent-500 text-accent-on ring-2 ring-ink-900">
              <Camera size={12} />
            </span>
          </span>
          <div className="min-w-0 flex-1">
            <div className="font-display text-lg uppercase text-gradient">Il tuo profilo</div>
            <span className="btn-accent btn-sm mt-1.5">Cambia foto</span>
          </div>
        </div>
      </Mock>
    ),
  },
  {
    title: '2 · Ci sei o fai pacco?',
    text: 'Nella scheda Serata trovi data, ora, casa e buy-in. Premi 🔥 Ci sono per confermare o 📦 Pacco se non vieni. Chi conferma e poi sparisce finisce tra i paccari.',
    demo: (
      <Mock>
        <div className="grid grid-cols-2 gap-2">
          <div className="rounded-2xl bg-gradient-to-br from-ok-300 to-ok-500 py-4 text-center font-display text-xl uppercase text-ink-950 shadow-lg shadow-ok-500/40">
            <div className="text-2xl">🔥</div>Ci sono
          </div>
          <div className="rounded-2xl bg-hot-500/15 py-4 text-center font-display text-xl uppercase text-hot-400 ring-1 ring-hot-500/40">
            <div className="text-2xl">📦</div>Pacco
          </div>
        </div>
        <div className="mt-3 text-[10px] font-extrabold uppercase tracking-[0.18em] text-stone-400">Confermati · 3</div>
        <div className="mt-1.5 flex flex-wrap gap-1.5">
          <span className="chip !border-ok-500/40 !bg-ok-500/10">🦈 Marco</span>
          <span className="chip !border-ok-500/40 !bg-ok-500/10">🐺 Luca</span>
          <span className="chip !border-ok-500/40 !bg-ok-500/10">🎩 Tu</span>
        </div>
      </Mock>
    ),
  },
  {
    title: '3 · Il biglietto d’ingresso',
    text: 'Chi organizza manda i biglietti: arrivano su WhatsApp e qui nell’app. Quando arrivi alla serata apri il tuo biglietto nella scheda Serata e strappalo: tutti vedono chi è già lì, e il biglietto finisce nella collezione del tuo profilo.',
    demo: (
      <div className="mx-auto w-full max-w-[270px]">
        <div className="ticket">
          <div className="ticket-top px-4 pb-6 pt-3.5 text-white">
            <div className="flex items-center justify-between text-[9px] font-extrabold uppercase tracking-[0.2em] text-white/80">
              <span>♠ I Ludopatici</span>
              <span>N° 0427</span>
            </div>
            <div className="mt-2 font-display text-[1.7rem] uppercase leading-none">Torneo di Natale</div>
            <div className="mt-2.5 flex items-end gap-2.5">
              <span className="font-display text-6xl leading-[0.8]">18</span>
              <span className="font-display text-lg uppercase leading-none">
                Dicembre
                <span className="mt-1 block font-sans text-[10px] font-extrabold tracking-[0.2em] text-white/80">ore 21:00</span>
              </span>
            </div>
          </div>
          <div className="ticket-bottom flex items-center justify-between gap-2 px-4 pb-3.5 pt-3.5 text-[10px] font-extrabold uppercase tracking-[0.2em] text-alt-300">
            <span className="flex items-center gap-1.5">
              <Scissors size={12} /> Strappa all’ingresso
            </span>
            <ChevronsDown size={16} className="animate-bounce text-stone-400" />
          </div>
        </div>
      </div>
    ),
  },
  {
    title: '4 · Chi porta cosa',
    text: 'Sotto c’è la lista della spesa: tocca Lo porto io su birre, fiche o patatine, oppure aggiungi altro. Il tasto con l’indirizzo apre Google Maps fino a casa dell’host.',
    demo: (
      <Mock className="space-y-2">
        <Row left="🍺 Birre" right={<span className="chip">🐺 Luca</span>} />
        <Row left="🎰 Fiche" right={<span className="btn-accent btn-sm">Lo porto io</span>} />
        <Row left="🥔 Patatine" right={<span className="btn-accent btn-sm">Lo porto io</span>} />
        <div className="btn-accent w-full"><Navigation size={15} /> Via Roma 1</div>
      </Mock>
    ),
  },
  {
    title: '5 · Classifica e gufate',
    text: 'Dopo ogni serata la classifica si aggiorna da sola: saldo in euro, punti, vittorie, rebuy. Tocca un nome per le statistiche, tocca 📣 per gufarlo con un insulto da mandare su WhatsApp.',
    demo: (
      <Mock className="space-y-2">
        {[
          ['1', '🤡 Dani', '+143€', 'text-ok-400'],
          ['2', '🐍 Sara', '+48€', 'text-ok-400'],
          ['7', '🐷 Pippo', '-90€', 'text-hot-400'],
        ].map(([n, name, v, c]) => (
          <div key={n} className="flex items-center gap-2 rounded-2xl bg-black/30 px-3 py-2">
            <span className={`w-5 font-display text-2xl ${n === '7' ? 'text-stone-500' : 'text-gradient'}`}>{n}</span>
            <span className="flex-1 truncate text-sm font-bold">{name}</span>
            <span className={`font-display text-xl ${c}`}>{v}</span>
            <span className="btn-hot !p-1.5"><Megaphone size={13} /></span>
          </div>
        ))}
      </Mock>
    ),
  },
  {
    title: '6 · Il timer dei bui',
    text: 'Durante la partita la scheda Timer scandisce i livelli dei bui e suona a ogni cambio. Si avvia con ▶︎ e i bui si cambiano dal tasto Bui.',
    demo: (
      <Mock className="flex flex-col items-center !py-5">
        <div className="flex h-36 w-36 flex-col items-center justify-center rounded-full border-[10px] border-accent-400/80 shadow-[0_0_24px] shadow-accent-500/50">
          <div className="font-display text-4xl leading-none">15:00</div>
          <div className="mt-1 rounded-full bg-white/10 px-2.5 py-0.5 font-display text-sm text-accent-300">25 / 50</div>
        </div>
      </Mock>
    ),
  },
  {
    title: '7 · Poker online',
    text: 'Nella scheda Poker apri un tavolo (ingresso in euro, posti, velocità dei bui) e mandi l’invito su WhatsApp: ognuno gioca dal suo telefono, con tutte le regole del Texas Hold’em. Si punta con le fiches colorate e a fine partita l’app dice chi deve a chi. Dal Bar ordini da bere, al tavolo c’è la chat (anche coi vocali), col 📞 vi chiamate e vi sentite tutti mentre giocate, e il pallino verde ti dice chi è online.',
    demo: (
      <Mock className="!p-4">
        <div className="relative mx-auto h-32 w-full rounded-[50%] bg-gradient-to-b from-brand-500 to-brand-800 shadow-[inset_0_0_30px_rgb(0_0_0/0.5)] ring-[6px] ring-ink-700">
          <div className="absolute left-1/2 top-1/2 flex -translate-x-1/2 -translate-y-1/2 gap-1">
            {['A♠', 'K♥', '7♦'].map((c) => (
              <span key={c} className={`flex h-10 w-7 items-center justify-center rounded bg-white text-xs font-extrabold ${c.includes('♥') || c.includes('♦') ? 'text-[#d3183a]' : 'text-[#17131f]'}`}>{c}</span>
            ))}
            <span className="h-10 w-7 rounded border border-dashed border-white/25" />
            <span className="h-10 w-7 rounded border border-dashed border-white/25" />
          </div>
          <span className="absolute left-1/2 top-2 -translate-x-1/2 rounded-full bg-black/50 px-2 text-[10px] font-extrabold">Piatto 1.200</span>
        </div>
        <div className="mt-3 grid grid-cols-3 gap-1.5 text-center text-[11px] font-extrabold">
          <span className="rounded-full bg-hot-500/15 py-1.5 text-hot-400 ring-1 ring-hot-500/40">Lascia</span>
          <span className="rounded-full bg-gradient-to-br from-ok-300 to-ok-500 py-1.5 text-ink-950">Chiama 200</span>
          <span className="rounded-full bg-gradient-to-br from-accent-400 to-accent-600 py-1.5 text-accent-on">Rilancia</span>
        </div>
      </Mock>
    ),
  },
  {
    title: 'Per chi organizza',
    text: 'Con la matita ✏️ crei o modifichi la serata (anche con un titolo), poi mandi i biglietti 🎟️ su WhatsApp. A fine partita tocca Inserisci i risultati: la classifica si aggiorna per tutti. In ⚙️ gestisci giocatori, tema e link d’invito, e trovi come mettere l’app sulla Home.',
    last: true,
    demo: (
      <Mock className="space-y-2">
        <Row left="Crea o modifica la serata" right={<span className="btn-ghost !p-2"><Pencil size={14} /></span>} />
        <Row left="Manda i biglietti" right={<span className="btn-ghost !p-2"><TicketIcon size={14} /></span>} />
        <Row left="Inserisci i risultati" right={<span className="btn-accent !p-2"><Trophy size={14} /></span>} />
        <Row left="Giocatori, tema, invito" right={<span className="btn-ghost !p-2"><Cog size={14} /></span>} />
      </Mock>
    ),
  },
];

export default function Tutorial({ onClose, onName, hasName }) {
  const ref = useRef(null);
  const [i, setI] = useState(0);
  const last = i === SLIDES.length - 1;

  const go = useCallback((n) => {
    const el = ref.current;
    if (!el) return;
    const k = Math.max(0, Math.min(SLIDES.length - 1, n));
    el.scrollTo({ left: k * el.clientWidth, behavior: 'smooth' });
  }, []);

  const onScroll = () => {
    const el = ref.current;
    if (el) setI(Math.round(el.scrollLeft / el.clientWidth));
  };

  useEffect(() => {
    const key = (e) => {
      if (e.key === 'ArrowRight') go(i + 1);
      if (e.key === 'ArrowLeft') go(i - 1);
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', key);
    return () => window.removeEventListener('keydown', key);
  }, [i, go, onClose]);

  return (
    <div className="fixed inset-0 z-[60] flex flex-col bg-ink-950/95 backdrop-blur-xl" role="dialog" aria-modal="true" aria-label="Guida all'app">
      <div className="safe-t flex items-center justify-between px-5 pt-3">
        <span className="font-display text-sm uppercase tracking-[0.3em] text-alt-300">Guida · {i + 1}/{SLIDES.length}</span>
        <button className="flex items-center gap-1 rounded-full bg-white/[0.08] px-3 py-2 text-xs font-extrabold text-stone-200" onClick={onClose}>
          Salta <X size={14} />
        </button>
      </div>

      <div ref={ref} onScroll={onScroll} className="no-scrollbar flex min-h-0 flex-1 snap-x snap-mandatory overflow-x-auto">
        {SLIDES.map((s, k) => (
          <section key={k} className="flex w-full min-w-0 shrink-0 snap-center flex-col overflow-y-auto px-6 pb-4 pt-6" aria-hidden={k !== i}>
            <div className="flex flex-1 flex-col justify-center">
              <div className="mx-auto w-full max-w-sm">
                {s.demo}
                <h2 className="mt-7 font-display text-[2rem] uppercase leading-none tracking-wide">{s.title}</h2>
                <p className="mt-3 text-[15px] leading-relaxed text-stone-300">{s.text}</p>
                {s.nameCta && !hasName && (
                  <button className="btn-accent mt-5 w-full !py-3.5" onClick={onName}>Registrati adesso</button>
                )}
              </div>
            </div>
          </section>
        ))}
      </div>

      <div className="safe-b px-5 pb-5 pt-2">
        <div className="mb-4 flex justify-center gap-2">
          {SLIDES.map((_, k) => (
            <button
              key={k}
              onClick={() => go(k)}
              aria-label={`Vai alla pagina ${k + 1}`}
              className={`h-2 rounded-full transition-all ${k === i ? 'w-7 bg-gradient-to-r from-accent-400 to-alt-400' : 'w-2 bg-white/25'}`}
            />
          ))}
        </div>
        <div className="mx-auto flex max-w-sm gap-2">
          <button className="btn-ghost !px-4" onClick={() => go(i - 1)} disabled={i === 0} aria-label="Indietro"><ChevronLeft size={18} /></button>
          {last ? (
            hasName ? (
              <button className="btn-accent flex-1 !py-3.5" onClick={onClose}>Iniziamo</button>
            ) : (
              <button className="btn-accent flex-1 !py-3.5" onClick={onName}>Registrati e inizia</button>
            )
          ) : (
            <button className="btn-accent flex-1 !py-3.5" onClick={() => go(i + 1)}>Avanti <ChevronRight size={18} /></button>
          )}
        </div>
      </div>
    </div>
  );
}
