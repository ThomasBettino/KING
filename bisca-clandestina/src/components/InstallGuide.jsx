import { useEffect, useState } from 'react';
import { Share, SquarePlus, Ellipsis, EllipsisVertical, Download, Link2, Check } from 'lucide-react';
import Modal from './Modal.jsx';
import { useStore } from '../lib/store.jsx';
import { isIOS, isAndroid, isStandalone, isInAppBrowser, isIOSOtherBrowser, canPromptInstall, onInstallAvailable, promptInstall } from '../lib/platform.js';

const Step = ({ n, children }) => (
  <li className="flex gap-3">
    <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-accent-500/20 font-display text-base text-accent-300 ring-1 ring-accent-400/50">{n}</span>
    <div className="pt-0.5 text-[15px] leading-relaxed text-stone-200">{children}</div>
  </li>
);
const Key = ({ children }) => (
  <span className="mx-0.5 inline-flex items-center gap-1 whitespace-nowrap rounded-lg bg-white/10 px-1.5 py-0.5 align-middle text-sm font-bold text-white">{children}</span>
);

/** Come mettere l'app sulla schermata Home (iPhone, Android). */
export default function InstallGuide({ onClose }) {
  const { invite } = useStore();
  const [can, setCan] = useState(canPromptInstall);
  const [copied, setCopied] = useState(false);
  useEffect(() => onInstallAvailable(setCan), []);

  const ios = isIOS();
  const android = isAndroid();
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

  const iosSteps = (
    <ol className="space-y-3">
      <Step n={1}>
        Apri il link dell’app con <b>Safari</b>{isIOSOtherBrowser() ? ' (va bene anche il browser che stai usando, dal suo tasto Condividi)' : ''}.
      </Step>
      <Step n={2}>
        Tocca <Key><Share size={15} /> Condividi</Key> nella barra del browser. Se non lo vedi, tocca prima <Key><Ellipsis size={15} /></Key> accanto all’indirizzo.
      </Step>
      <Step n={3}>
        Scorri in basso e tocca <Key><SquarePlus size={15} /> Aggiungi alla schermata Home</Key>.
      </Step>
      <Step n={4}>
        Tocca <Key>Aggiungi</Key> in alto a destra. Sulla Home compare l’icona ♠ <b>Ludopatici</b>: d’ora in poi apri l’app da lì.
      </Step>
    </ol>
  );
  const iosNote = (
    <p className="mt-4 rounded-2xl border border-alt-400/30 bg-alt-500/10 p-3 text-sm leading-snug text-stone-300">
      📦 Sull’iPhone l’icona sulla Home ha una memoria tutta sua. Se la prima volta che la apri non vedi i dati del gruppo, incolla il link d’invito (nella scheda Serata o in ⚙️), poi tocca ❓ e scegli il tuo nome.
    </p>
  );
  const androidSteps = can ? (
    <button className="btn-accent w-full !py-3.5" onClick={async () => (await promptInstall()) && onClose()}>
      <Download size={17} /> Installa l’app
    </button>
  ) : (
    <ol className="space-y-3">
      <Step n={1}>Apri il link dell’app con <b>Chrome</b>.</Step>
      <Step n={2}>Tocca il menu <Key><EllipsisVertical size={15} /></Key> in alto a destra.</Step>
      <Step n={3}>Tocca <Key>Installa app</Key> oppure <Key>Aggiungi a schermata Home</Key> e conferma.</Step>
    </ol>
  );

  return (
    <Modal title="📲 Sulla Home" onClose={onClose}>
      <p className="-mt-1 mb-4 text-sm text-stone-400">Così si apre come un’app vera, a tutto schermo e con la sua icona.</p>

      {isStandalone() ? (
        <p className="rounded-2xl border border-ok-500/30 bg-ok-500/10 p-3 text-sm font-bold text-ok-300">✅ Fatto: stai già usando l’app dalla schermata Home.</p>
      ) : (
        <>
          {isInAppBrowser() && (
            <p className="mb-4 rounded-2xl border border-hot-500/40 bg-hot-500/10 p-3 text-sm leading-snug text-stone-200">
              ⚠️ Sei dentro un’altra app (Instagram, Facebook…): da qui non si può. Copia il link qui sotto e aprilo in {ios ? 'Safari' : 'Chrome'}.
            </p>
          )}
          {ios && (
            <>
              {iosSteps}
              {iosNote}
            </>
          )}
          {android && androidSteps}
          {!ios && !android && (
            <div className="space-y-5">
              {can && androidSteps}
              <div>
                <h3 className="mb-2 font-display text-lg uppercase tracking-wide">iPhone</h3>
                {iosSteps}
              </div>
              {!can && (
                <div>
                  <h3 className="mb-2 font-display text-lg uppercase tracking-wide">Android</h3>
                  {androidSteps}
                </div>
              )}
            </div>
          )}
        </>
      )}

      <button className="btn-ghost mt-5 w-full" onClick={copy}>
        {copied ? <Check size={16} /> : <Link2 size={16} />} {copied ? 'Link copiato!' : 'Copia il link dell’app'}
      </button>
    </Modal>
  );
}
