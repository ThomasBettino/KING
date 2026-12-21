import { useEffect, useState } from 'react';
import { ClipboardCopy, Check, ExternalLink, RefreshCw } from 'lucide-react';

/** URL dell'editor SQL del progetto Supabase (dal suo indirizzo https://<ref>.supabase.co) */
const projectRef = (url) => /^(?:https?:\/\/)?([a-z0-9-]+)\.supabase\.(?:co|in)/i.exec((url || '').trim())?.[1] || null;
const sqlEditorUrl = (url) => (projectRef(url) ? `https://supabase.com/dashboard/project/${projectRef(url)}/sql/new` : 'https://supabase.com/dashboard/projects');
const authUrl = (url) => (projectRef(url) ? `https://supabase.com/dashboard/project/${projectRef(url)}/auth/providers` : 'https://supabase.com/dashboard/projects');

const Step = ({ n, children }) => (
  <li className="flex gap-3">
    <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-accent-500/20 font-display text-accent-300 ring-1 ring-accent-400/50">{n}</span>
    <div className="min-w-0 flex-1 pt-0.5 text-sm leading-snug text-stone-300">{children}</div>
  </li>
);

/**
 * Il poker online va attivato una volta: si incolla poker.sql nel SQL Editor di Supabase.
 * mode "update": lo script c'è ma è vecchio (stessi passaggi, si rifà senza perdere le partite).
 */
export default function PokerSetup({ cfg, onRetry, checking, mode = 'setup' }) {
  const upd = mode === 'update';
  const [sql, setSql] = useState('');
  const [copied, setCopied] = useState(false);
  useEffect(() => {
    let alive = true;
    import('../../../supabase/poker.sql?raw').then((m) => alive && setSql(m.default));
    return () => {
      alive = false;
    };
  }, []);
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(sql);
    } catch {
      // senza permesso per gli appunti: si seleziona a mano dal riquadro qui sotto
      const ta = document.getElementById('poker-sql');
      ta?.focus();
      ta?.select();
      return;
    }
    setCopied(true);
    setTimeout(() => setCopied(false), 2500);
  };

  return (
    <div className="card">
      <div className="text-4xl">{upd ? '🔀' : '🧰'}</div>
      <h2 className="mt-1 font-display text-2xl uppercase tracking-wide">{upd ? 'Aggiorna il poker' : 'Attiva il poker online'}</h2>
      {upd ? (
        <p className="mt-1 text-sm text-stone-400">
          C’è uno script nuovo: <b className="text-stone-200">ognuno entra con email e password</b> e nessuno può più giocare, pagare o scrivere col nome di un altro.
          Ci sono anche il mazzo mescolato da manuale e «Chiedi di mostrare le carte». Si fa <b className="text-stone-200">una volta sola</b>, la deve fare chi ha creato il progetto Supabase del gruppo.
          Partite, serate e saldi restano come sono; dopo, tutti entrano con un account e scelgono il loro nome.
        </p>
      ) : (
        <p className="mt-1 text-sm text-stone-400">
          Si fa <b className="text-stone-200">una volta sola</b>, e la deve fare chi ha creato il progetto Supabase del gruppo (quello che ha fatto la sincronizzazione). Ci vuole un minuto.
          Non tocca serate e classifica: aggiunge solo i tavoli del poker.
        </p>
      )}
      <ol className="mt-4 space-y-3.5">
        <Step n={1}>
          Copia lo script:
          <button className="btn-accent btn-sm mt-1.5 flex" onClick={copy} disabled={!sql}>
            {copied ? <Check size={14} /> : <ClipboardCopy size={14} />} {copied ? 'Copiato!' : 'Copia lo script SQL'}
          </button>
        </Step>
        <Step n={2}>
          Apri il <b>SQL Editor</b> del progetto (accedi a Supabase se te lo chiede):
          <a className="btn-ghost btn-sm mt-1.5 flex w-max" href={sqlEditorUrl(cfg.url)} target="_blank" rel="noreferrer">
            <ExternalLink size={14} /> Apri SQL Editor
          </a>
        </Step>
        <Step n={3}>
          Incolla tutto nel riquadro e premi <b>Run</b> (in basso a destra). Deve comparire <b>«Success. No rows returned»</b>.
        </Step>
        <Step n={4}>
          Così gli amici si registrano senza aspettare email (Supabase le manda solo a chi gestisce il progetto): in <b>Authentication → Sign In / Providers → Email</b> spegni <b>«Confirm email»</b> e salva.
          Chi si era registrato quando era ancora accesa va cancellato in <b>Authentication → Users</b> e si registra di nuovo.
          <a className="btn-ghost btn-sm mt-1.5 flex w-max" href={authUrl(cfg.url)} target="_blank" rel="noreferrer">
            <ExternalLink size={14} /> Apri le impostazioni di Auth
          </a>
        </Step>
        <Step n={5}>
          Torna qui e tocca:
          <button className="btn-ok btn-sm mt-1.5 flex" onClick={onRetry} disabled={checking}>
            <RefreshCw size={14} className={checking ? 'animate-spin' : ''} /> Fatto, controlla
          </button>
        </Step>
      </ol>
      <details className="mt-4">
        <summary className="cursor-pointer text-xs font-bold text-stone-500">Vedi lo script</summary>
        <textarea id="poker-sql" readOnly value={sql} className="input mt-2 h-40 font-mono !text-[11px] leading-snug" />
      </details>
      <p className="mt-3 text-xs text-stone-500">Non sei tu ad aver creato il progetto? Manda questa pagina a chi l’ha fatto.</p>
    </div>
  );
}
