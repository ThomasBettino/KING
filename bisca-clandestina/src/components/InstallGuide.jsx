import { useEffect, useState } from 'react';
import {
  Share, SquarePlus, EllipsisVertical, Download, Link2, Check, ChevronLeft, ChevronRight,
  BookOpen, Copy, Star, Lock, Compass, Chrome, History, Plus, Smartphone,
} from 'lucide-react';
import Modal from './Modal.jsx';
import { useStore } from '../lib/store.jsx';
import { isAndroid, isStandalone, isInAppBrowser, canPromptInstall, onInstallAvailable, promptInstall } from '../lib/platform.js';

/* ---- pezzetti per le "finte schermate" di ogni passo ---- */
const Screen = ({ children, className = '' }) => (
  <div className={`mt-2.5 overflow-hidden rounded-2xl border border-white/10 bg-ink-800/80 p-2.5 text-[12px] text-stone-300 ${className}`}>{children}</div>
);
/** l'elemento da toccare, evidenziato */
const Tap = ({ children, className = '' }) => (
  <span className={`inline-flex animate-pulse items-center justify-center rounded-xl bg-accent-500/25 text-accent-300 ring-2 ring-accent-400 ${className}`}>{children}</span>
);
const Url = () => (
  <div className="flex min-w-0 flex-1 items-center gap-1.5 rounded-full bg-white/[0.08] px-3 py-1.5">
    <Lock size={11} className="shrink-0 text-stone-400" />
    <span className="truncate">thomasbettino.github.io</span>
  </div>
);
const Item = ({ icon, children, hot = false }) => (
  <div className={`flex items-center justify-between gap-2 rounded-xl px-3 py-2 ${hot ? 'animate-pulse bg-accent-500/20 font-bold text-white ring-2 ring-accent-400' : 'text-stone-400'}`}>
    <span className="truncate">{children}</span>
    {icon}
  </div>
);
const AppIcon = ({ round = false, hot = false }) => (
  <span className={`flex h-9 w-9 shrink-0 items-center justify-center bg-gradient-to-br from-accent-400 to-brand-600 text-base text-white ${round ? 'rounded-full' : 'rounded-[10px]'} ${hot ? 'animate-pulse ring-2 ring-accent-400' : ''}`}>♠</span>
);
const HomeScreen = ({ round = false }) => (
  <div className="grid grid-cols-4 gap-2 px-1 py-1">
    {[0, 1, 2].map((i) => (
      <div key={i} className="flex flex-col items-center gap-1">
        <span className={`h-9 w-9 bg-white/10 ${round ? 'rounded-full' : 'rounded-[10px]'}`} />
        <span className="h-1.5 w-7 rounded bg-white/10" />
      </div>
    ))}
    <div className="flex flex-col items-center gap-1">
      <AppIcon round={round} hot />
      <span className="text-[9px] font-bold text-white">Ludopatici</span>
    </div>
  </div>
);

const IOS_STEPS = [
  {
    title: 'Apri il link con Safari',
    text: 'Usa il link d’invito che ti hanno mandato. Se si apre dentro un’altra app, scegli «Apri in Safari».',
    screen: (
      <Screen>
        <div className="flex items-center gap-2">
          <Tap className="h-7 w-7 !rounded-full"><Compass size={16} /></Tap>
          <Url />
        </div>
      </Screen>
    ),
  },
  {
    title: 'Tocca Condividi',
    text: 'È il quadrato con la freccia in su, nella barra di Safari. Sugli iPhone più nuovi tocca prima ··· accanto all’indirizzo.',
    screen: (
      <Screen>
        <div className="flex items-center justify-around text-stone-500">
          <ChevronLeft size={18} />
          <ChevronRight size={18} />
          <Tap className="h-8 w-8"><Share size={17} /></Tap>
          <BookOpen size={17} />
          <Copy size={17} />
        </div>
      </Screen>
    ),
  },
  {
    title: 'Tocca «Aggiungi alla schermata Home»',
    text: 'È nell’elenco che si apre: se non la vedi, scorri verso il basso.',
    screen: (
      <Screen className="space-y-0.5">
        <Item icon={<Copy size={14} />}>Copia</Item>
        <Item icon={<Star size={14} />}>Aggiungi ai Preferiti</Item>
        <Item hot icon={<SquarePlus size={15} />}>Aggiungi alla schermata Home</Item>
      </Screen>
    ),
  },
  {
    title: 'Tocca «Aggiungi»',
    text: 'In alto a destra. Se c’è l’opzione «Apri come app web», lasciala attiva.',
    screen: (
      <Screen>
        <div className="flex items-center justify-between gap-2">
          <span className="text-alt-300">Annulla</span>
          <span className="truncate font-bold text-white">Aggiungi a Home</span>
          <Tap className="px-2 py-0.5 font-bold">Aggiungi</Tap>
        </div>
        <div className="mt-2 flex items-center gap-2 rounded-xl bg-white/[0.06] p-2">
          <AppIcon />
          <span className="font-bold text-white">Ludopatici</span>
        </div>
      </Screen>
    ),
  },
  {
    title: 'Fatto!',
    text: 'Sulla Home c’è l’icona ♠ Ludopatici: d’ora in poi apri l’app da lì.',
    screen: (
      <Screen>
        <HomeScreen />
      </Screen>
    ),
  },
];

const ANDROID_STEPS = [
  {
    title: 'Apri il link con Chrome',
    text: 'Se il link si apre dentro WhatsApp, tocca ⋮ in alto e poi «Apri in Chrome».',
    screen: (
      <Screen>
        <div className="flex items-center gap-2">
          <Tap className="h-7 w-7 !rounded-full"><Chrome size={16} /></Tap>
          <Url />
        </div>
      </Screen>
    ),
  },
  {
    title: 'Tocca ⋮ in alto a destra',
    text: 'Sono i tre puntini accanto all’indirizzo.',
    screen: (
      <Screen>
        <div className="flex items-center gap-2">
          <Url />
          <Tap className="h-8 w-8"><EllipsisVertical size={17} /></Tap>
        </div>
      </Screen>
    ),
  },
  {
    title: 'Tocca «Aggiungi a schermata Home»',
    text: 'Su alcuni telefoni si chiama «Installa app».',
    screen: (
      <Screen className="space-y-0.5">
        <Item icon={<Plus size={14} />}>Nuova scheda</Item>
        <Item icon={<History size={14} />}>Cronologia</Item>
        <Item hot icon={<Smartphone size={15} />}>Aggiungi a schermata Home</Item>
      </Screen>
    ),
  },
  {
    title: 'Tocca «Installa»',
    text: 'Conferma nella finestra che compare.',
    screen: (
      <Screen>
        <div className="font-bold text-white">Installa app</div>
        <div className="mt-2 flex items-center gap-2">
          <AppIcon round />
          <span className="font-bold text-white">I Ludopatici</span>
        </div>
        <div className="mt-2 flex items-center justify-end gap-3">
          <span className="px-2 py-1 text-alt-300">Annulla</span>
          <Tap className="px-3 py-1 font-bold">Installa</Tap>
        </div>
      </Screen>
    ),
  },
  {
    title: 'Fatto!',
    text: 'Trovi l’icona ♠ Ludopatici sulla Home e tra le app: aprila da lì.',
    screen: (
      <Screen>
        <HomeScreen round />
      </Screen>
    ),
  },
];

/** Guida passo passo per mettere l'app sulla schermata Home, iPhone e Android. */
export default function InstallGuide({ onClose }) {
  const { invite } = useStore();
  const [tab, setTab] = useState(() => (isAndroid() ? 'android' : 'ios'));
  const [can, setCan] = useState(canPromptInstall);
  const [copied, setCopied] = useState(false);
  useEffect(() => onInstallAvailable(setCan), []);

  const link = invite || `${location.origin}${location.pathname}`;
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(link);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      prompt('Copia il link:', link);
    }
  };
  const steps = tab === 'ios' ? IOS_STEPS : ANDROID_STEPS;

  return (
    <Modal title="📲 Sulla Home" onClose={onClose}>
      <p className="-mt-1 mb-4 text-sm text-stone-400">Così l’app si apre a tutto schermo e con la sua icona, come un’app vera.</p>

      {isStandalone() && (
        <p className="mb-4 rounded-2xl border border-ok-500/30 bg-ok-500/10 p-3 text-sm font-bold text-ok-300">
          ✅ La stai già usando dalla Home. Qui sotto i passi per aiutare gli amici.
        </p>
      )}
      {isInAppBrowser() && (
        <p className="mb-4 rounded-2xl border border-hot-500/40 bg-hot-500/10 p-3 text-sm leading-snug text-stone-200">
          ⚠️ Sei dentro un’altra app (Instagram, Facebook…): da qui non si può. Copia il link in fondo e aprilo in Safari o Chrome.
        </p>
      )}

      <div className="mb-5 grid grid-cols-2 gap-1 rounded-full border border-white/10 bg-black/30 p-1" role="tablist" aria-label="Telefono">
        {[['ios', '🍏 iPhone'], ['android', '🤖 Android']].map(([id, label]) => (
          <button
            key={id}
            role="tab"
            aria-selected={tab === id}
            onClick={() => setTab(id)}
            className={`rounded-full py-2.5 text-sm font-extrabold transition ${tab === id ? 'bg-gradient-to-br from-accent-400 to-accent-600 text-accent-on shadow-lg shadow-accent-500/30' : 'text-stone-400'}`}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === 'android' && can && (
        <div className="mb-5">
          <button className="btn-accent w-full !py-3.5" onClick={async () => (await promptInstall()) && onClose()}>
            <Download size={17} /> Installa adesso
          </button>
          <p className="mt-2 text-center text-xs text-stone-500">oppure a mano, così:</p>
        </div>
      )}

      <ol className="space-y-5" role="tabpanel">
        {steps.map((s, i) => (
          <li key={s.title} className="flex gap-3">
            <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-accent-500/20 font-display text-base text-accent-300 ring-1 ring-accent-400/50">{i + 1}</span>
            <div className="min-w-0 flex-1">
              <div className="font-bold leading-snug text-white">{s.title}</div>
              <p className="mt-0.5 text-sm leading-snug text-stone-400">{s.text}</p>
              {s.screen}
            </div>
          </li>
        ))}
      </ol>

      {tab === 'ios' && (
        <p className="mt-5 rounded-2xl border border-alt-400/30 bg-alt-500/10 p-3 text-sm leading-snug text-stone-300">
          📦 Sull’iPhone l’icona ha una memoria tutta sua: se la prima volta non vedi i dati del gruppo, incolla il link d’invito quando l’app te lo chiede e scegli il tuo nome.
        </p>
      )}

      <button className="btn-ghost mt-5 w-full" onClick={copy}>
        {copied ? <Check size={16} /> : <Link2 size={16} />} {copied ? 'Link copiato!' : 'Copia il link da mandare agli amici'}
      </button>
    </Modal>
  );
}
