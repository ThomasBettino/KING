/** @type {import('tailwindcss').Config} */
// I colori sono variabili CSS (vedi src/index.css) così i temi si cambiano a runtime.
const scale = (name, steps) =>
  Object.fromEntries(steps.map((s) => [s, `rgb(var(--${name}-${s}) / <alpha-value>)`]));

export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        ink: scale('ink', [950, 900, 800, 700, 600, 500]), // superfici
        accent: { ...scale('accent', [300, 400, 500, 600]), on: 'rgb(var(--on-accent) / <alpha-value>)' }, // azione principale
        brand: scale('brand', [500, 600, 700, 800, 900, 950]), // colore secondario (hero, avatar)
        alt: scale('alt', [300, 400, 500]), // luce di contrasto
        ok: scale('ok', [300, 400, 500]), // positivo
        hot: scale('hot', [400, 500, 600]), // pericolo / pacco
        stone: scale('fg', [100, 200, 300, 400, 500, 600]), // testi
      },
      fontFamily: {
        display: ['Anton', 'Impact', 'Haettenschweiler', '"Arial Narrow Bold"', 'sans-serif'],
        sans: ['"DM Sans Variable"', '"DM Sans"', 'ui-sans-serif', 'system-ui', '-apple-system', '"Segoe UI"', 'Roboto', 'sans-serif'],
      },
      keyframes: {
        fall: { '0%': { transform: 'translateY(-10vh) rotate(0deg)', opacity: 1 }, '100%': { transform: 'translateY(110vh) rotate(540deg)', opacity: 0.9 } },
        shake: { '0%,100%': { transform: 'translateX(0)' }, '20%': { transform: 'translateX(-8px) rotate(-2deg)' }, '40%': { transform: 'translateX(8px) rotate(2deg)' }, '60%': { transform: 'translateX(-6px)' }, '80%': { transform: 'translateX(6px)' } },
        pop: { '0%': { transform: 'scale(.6)', opacity: 0 }, '70%': { transform: 'scale(1.08)', opacity: 1 }, '100%': { transform: 'scale(1)' } },
        flash: { '0%,100%': { opacity: 0 }, '10%,60%': { opacity: 1 } },
        stamp: { '0%': { transform: 'scale(2.4) rotate(-12deg)', opacity: 0 }, '60%': { transform: 'scale(.92) rotate(-12deg)', opacity: 1 }, '100%': { transform: 'scale(1) rotate(-12deg)', opacity: 1 } },
        'ticket-in': { '0%': { transform: 'translateY(70px) rotate(-7deg) scale(.88)', opacity: 0 }, '100%': { transform: 'none', opacity: 1 } },
        'toast-in': { '0%': { transform: 'translateY(24px)', opacity: 0 }, '100%': { transform: 'none', opacity: 1 } },
        // poker: la carta arriva dal centro del tavolo (solo il primo fotogramma: poi resta la sua rotazione)
        deal: { '0%': { transform: 'translateY(-22px) scale(.6)', opacity: 0 } },
        'float-up': { '0%': { transform: 'translateY(8px)', opacity: 0 }, '15%': { opacity: 1 }, '100%': { transform: 'translateY(-30px)', opacity: 0 } },
        'turn-glow': { '0%,100%': { boxShadow: '0 0 0 0 rgb(var(--accent-400) / 0.0)' }, '50%': { boxShadow: '0 0 22px 4px rgb(var(--accent-400) / 0.55)' } },
      },
      animation: {
        fall: 'fall 2.6s linear forwards',
        shake: 'shake .5s ease-in-out',
        pop: 'pop .35s ease-out',
        flash: 'flash 1.6s ease-out forwards',
        stamp: 'stamp .45s .25s ease-out both',
        'ticket-in': 'ticket-in .7s .1s cubic-bezier(.2,.9,.3,1.15) both',
        'toast-in': 'toast-in .3s ease-out both',
        deal: 'deal .38s cubic-bezier(.2,.8,.3,1.1) backwards',
        'float-up': 'float-up 2.2s ease-out forwards',
        'turn-glow': 'turn-glow 1.6s ease-in-out infinite',
      },
    },
  },
  plugins: [],
};
