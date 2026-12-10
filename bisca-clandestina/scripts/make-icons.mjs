// Genera le icone PNG dalla icon.svg usando Playwright/Chromium.
// Uso: npm run icons   (richiede 'playwright' installato, anche globalmente con NODE_PATH)
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const require = createRequire(import.meta.url); // rispetta NODE_PATH (playwright globale)
const { chromium } = require('playwright');
const dir = path.dirname(fileURLToPath(import.meta.url));
const pub = path.join(dir, '..', 'public');
const svg = fs.readFileSync(path.join(pub, 'icon.svg'), 'utf8');
const maskable = svg.replace('rx="96"', 'rx="0"').replace('<circle cx="256" cy="256" r="186"', '<circle cx="256" cy="256" r="150"').replace(/<circle cx="256" cy="256" r="150" fill="#0d0d0e"[^>]*\/>/, '<circle cx="256" cy="256" r="120" fill="#0d0d0e" stroke="#d4af37" stroke-width="6"/>').replace('y="318" font-size="210"', 'y="300" font-size="170"');

const browser = await chromium.launch();
async function render(markup, size, file) {
  const page = await browser.newPage({ viewport: { width: size, height: size } });
  await page.setContent(`<style>html,body{margin:0}svg{width:${size}px;height:${size}px;display:block}</style>${markup}`);
  await page.screenshot({ path: path.join(pub, file), omitBackground: true });
  await page.close();
}
await render(svg, 192, 'icon-192.png');
await render(svg, 512, 'icon-512.png');
await render(svg, 180, 'apple-touch-icon.png');
await render(maskable, 512, 'icon-maskable-512.png');
await browser.close();
console.log('Icone generate in public/');
