// Temi grafici: cambiano solo le variabili CSS definite in index.css.
export const THEMES = [
  { id: 'neon', name: 'Neon Notte', bar: '#080510', swatch: ['#f53496', '#7c5cff', '#50dcfc'] },
  { id: 'velluto', name: 'Velluto', bar: '#0e0608', swatch: ['#d0a040', '#aa2640', '#ec9664'] },
  { id: 'tavolo', name: 'Tavolo verde', bar: '#060a08', swatch: ['#d4af37', '#1b7a56', '#5ad4b0'] },
];
const KEY = 'bisca.v1.theme';

export function currentTheme() {
  try {
    const t = localStorage.getItem(KEY);
    if (THEMES.some((x) => x.id === t)) return t;
  } catch {
    /* ignore */
  }
  return 'neon';
}

export function applyTheme(id) {
  const t = THEMES.find((x) => x.id === id) || THEMES[0];
  document.documentElement.setAttribute('data-theme', t.id);
  const meta = document.querySelector('meta[name="theme-color"]');
  if (meta) meta.setAttribute('content', t.bar);
  try {
    localStorage.setItem(KEY, t.id);
  } catch {
    /* ignore */
  }
  return t.id;
}
