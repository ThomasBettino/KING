/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      colors: {
        felt: { 950: '#04160f', 900: '#072319', 800: '#0a3326', 700: '#0e4733', 600: '#146044', 500: '#1b7a56' },
        ink: { 950: '#070707', 900: '#0d0d0e', 800: '#141415', 700: '#1c1c1e', 600: '#27272a', 500: '#3a3a3f' },
        gold: { 300: '#f6dd8a', 400: '#e9c75a', 500: '#d4af37', 600: '#b08d1e' },
        blood: { 400: '#e0334f', 500: '#c2162f', 600: '#9b1025' },
      },
      fontFamily: {
        display: ['"Playfair Display"', 'Georgia', 'Cambria', 'serif'],
      },
      keyframes: {
        fall: { '0%': { transform: 'translateY(-10vh) rotate(0deg)', opacity: 1 }, '100%': { transform: 'translateY(110vh) rotate(540deg)', opacity: 0.9 } },
        shake: { '0%,100%': { transform: 'translateX(0)' }, '20%': { transform: 'translateX(-8px) rotate(-2deg)' }, '40%': { transform: 'translateX(8px) rotate(2deg)' }, '60%': { transform: 'translateX(-6px)' }, '80%': { transform: 'translateX(6px)' } },
        pop: { '0%': { transform: 'scale(.6)', opacity: 0 }, '70%': { transform: 'scale(1.08)', opacity: 1 }, '100%': { transform: 'scale(1)' } },
        flash: { '0%,100%': { opacity: 0 }, '10%,60%': { opacity: 1 } },
      },
      animation: {
        fall: 'fall 2.6s linear forwards',
        shake: 'shake .5s ease-in-out',
        pop: 'pop .35s ease-out',
        flash: 'flash 1.6s ease-out forwards',
      },
    },
  },
  plugins: [],
};
