import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// base './' => funziona ovunque (GitHub Pages in sottocartella, Netlify, Vercel...)
export default defineConfig({
  base: './',
  plugins: [react()],
});
