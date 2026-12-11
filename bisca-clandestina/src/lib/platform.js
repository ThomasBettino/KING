// Che telefono/browser è, e installazione dell'app sulla schermata Home.

const ua = () => (typeof navigator === 'undefined' ? '' : navigator.userAgent || '');

/** Aperta dall'icona sulla Home (non dentro il browser) */
export const isStandalone = () =>
  typeof window !== 'undefined' && (window.matchMedia?.('(display-mode: standalone)').matches || window.navigator.standalone === true);

export const isIOS = () =>
  /iPhone|iPad|iPod/i.test(ua()) || (typeof navigator !== 'undefined' && navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1);

export const isAndroid = () => /Android/i.test(ua());

/** Browser dentro altre app (Instagram, Facebook, Telegram…): da lì non si può aggiungere alla Home */
export const isInAppBrowser = () => /FBAN|FBAV|Instagram|Line\/|Telegram|Snapchat|TikTok|musical_ly/i.test(ua());

/** Su iPhone, browser diversi da Safari (Chrome, Firefox, Edge…) */
export const isIOSOtherBrowser = () => isIOS() && /CriOS|FxiOS|EdgiOS|OPiOS|GSA\//i.test(ua());

/* Android/Chrome: il browser propone l'installazione con l'evento beforeinstallprompt.
   Lo teniamo da parte per il pulsante "Installa l'app". */
let deferred = null;
const subs = new Set();
export function listenForInstall() {
  if (typeof window === 'undefined') return;
  window.addEventListener('beforeinstallprompt', (e) => {
    e.preventDefault();
    deferred = e;
    subs.forEach((f) => f(true));
  });
  window.addEventListener('appinstalled', () => {
    deferred = null;
    subs.forEach((f) => f(false));
  });
}
export const canPromptInstall = () => !!deferred;
export const onInstallAvailable = (f) => {
  subs.add(f);
  return () => subs.delete(f);
};
export async function promptInstall() {
  if (!deferred) return false;
  const e = deferred;
  deferred = null;
  e.prompt();
  const choice = await e.userChoice.catch(() => null);
  subs.forEach((f) => f(false));
  return choice?.outcome === 'accepted';
}
