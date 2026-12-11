import { useMemo, useState } from 'react';
import { X, Send, Shuffle } from 'lucide-react';
import { pick, waUrl } from '../lib/util.js';
import { play, buzz, unlockAudio } from '../lib/sounds.js';
import { useEffect } from 'react';
import { Avatar } from './ui.jsx';

const LINES = [
  '{n}, anche il mio gatto legge meglio le carte di te. E il gatto non sa leggere.',
  '{n} gioca a poker come io faccio la dieta: con tanta fiducia e zero risultati.',
  '{n}, il tuo bluff si vede da Google Earth.',
  'Dicono che {n} abbia un ottimo tell: apre la bocca.',
  '{n}, se la sfortuna fosse una squadra saresti il capitano.',
  'Ehi {n}: è un gioco di abilità. Sì, anche per te. Purtroppo.',
  '{n} ha pagato 4 volte per vedere il river. Il river non ha mai ricambiato.',
  'Il mio consiglio per {n}: Monopoli. Le banconote sono finte.',
  '{n}, il casinò ti ha già scritto: vuole mandarti un regalo di ringraziamento.',
  'Ogni volta che {n} dice "ho una mano forte" si sente un pianto in lontananza.',
  '{n}, se ti dico "fold" lo capisci o devo mimarlo?',
  'Nessuno ha mai visto {n} foldare. Nessuno ha neanche mai visto {n} vincere.',
  'Il portafoglio di {n} ha chiesto asilo politico altrove.',
  '{n}: "tanto è solo un gioco". Intanto sono tre Satispay che deve.',
  'Gufata ufficiale: {n}, stasera il river è contro di te. Già deciso.',
  '{n}, il tuo All-in è un atto di fede. Peccato che Dio stasera abbia altri impegni.',
  'Se {n} è il tuo avversario, ringrazia: vincere è un servizio sociale.',
  '{n} ha il poker face di un bambino a cui hai tolto il gelato.',
];
const RAIN = ['🍅', '🐓', '💸', '🤡', '🥶', '📉', '🪦', '🧂', '🙄', '🗑️'];

export default function Gufa({ player, onClose }) {
  const [seed, setSeed] = useState(0);
  const msg = useMemo(() => pick(LINES).replaceAll('{n}', player.name), [player, seed]);
  const drops = useMemo(
    () => Array.from({ length: 28 }, (_, i) => ({ e: RAIN[i % RAIN.length], l: Math.random() * 100, d: Math.random() * 1.2, s: 22 + Math.random() * 26 })),
    [seed]
  );

  useEffect(() => {
    unlockAudio();
    play(pick(['gallo', 'trombone', 'horn', 'drama']));
    buzz([120, 60, 120]);
  }, [seed]);

  return (
    <div className="fixed inset-0 z-[60] flex items-center justify-center bg-black/85 p-5" onClick={onClose}>
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        {drops.map((x, i) => (
          <span key={`${seed}-${i}`} className="absolute -top-10 animate-fall opacity-0" style={{ left: `${x.l}%`, animationDelay: `${x.d}s`, fontSize: x.s, animationFillMode: 'both' }}>{x.e}</span>
        ))}
      </div>
      <div className="relative w-full max-w-sm animate-shake rounded-3xl border-2 border-hot-500 bg-ink-900 p-5 text-center shadow-2xl shadow-hot-600/40" onClick={(e) => e.stopPropagation()}>
        <button className="absolute right-3 top-3 text-stone-500" onClick={onClose} aria-label="Chiudi"><X /></button>
        <div className="flex justify-center"><Avatar p={player} size={84} className="ring-2 !ring-hot-500" /></div>
        <div className="mt-2 font-display text-xs font-bold uppercase tracking-[0.3em] text-hot-400">Gufata per {player.name}</div>
        <p className="mt-3 text-lg font-semibold leading-snug text-stone-100">{msg}</p>
        <div className="mt-5 grid grid-cols-2 gap-2">
          <button className="btn-ghost" onClick={() => setSeed((s) => s + 1)}><Shuffle size={16} /> Un altro</button>
          <a className="btn-ok" href={waUrl(`📣 ${msg}`)} target="_blank" rel="noreferrer"><Send size={16} /> WhatsApp</a>
        </div>
      </div>
    </div>
  );
}
