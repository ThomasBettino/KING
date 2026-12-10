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
        glow: { '0%,100%': { boxShadow: '0 0 0 0 rgb(var(--hot-500) / .55)' }, '50%': { boxShadow: '0 0 34px 6px rgb(var(--hot-500) / .55)' } },
      },
      animation: {
        fall: 'fall 2.6s linear forwards',
        shake: 'shake .5s ease-in-out',
        pop: 'pop .35s ease-out',
        flash: 'flash 1.6s ease-out forwards',
        glow: 'glow 1.8s ease-in-out infinite',
      },
    },
  },
  plugins: [],
};
