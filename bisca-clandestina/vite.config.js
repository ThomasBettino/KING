import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Id della build: l'app lo confronta con dist/version.json per accorgersi degli aggiornamenti.
const BUILD = (process.env.GITHUB_SHA || Date.now().toString(36)).slice(0, 12);

const versionJson = {
  name: 'version-json',
  apply: 'build',
  generateBundle() {
    this.emitFile({ type: 'asset', fileName: 'version.json', source: JSON.stringify({ build: BUILD }) });
  },
};

// base './' => funziona ovunque (GitHub Pages in sottocartella, Netlify, Vercel...)
export default defineConfig({
  base: './',
  define: { __BUILD__: JSON.stringify(BUILD) },
  plugins: [react(), versionJson],
});
