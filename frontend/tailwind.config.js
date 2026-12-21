/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        circuit: {
          void: '#040907',
          bg: '#060d0a',
          surface: '#0a1511',
          raised: '#0e1d17',
          overlay: '#12261e',
          border: '#1c3329',
          'border-strong': '#2a4b3c',
          text: '#e8f1ec',
          muted: '#93aa9e',
          faint: '#647d70',
          forest: '#0f3d2e',
          emerald: '#10b981',
          lime: '#a3e635',
          cyan: '#22d3ee',
          amber: '#f59e0b',
          danger: '#f87171',
        },
      },
      fontFamily: {
        sans: [
          'Inter',
          'ui-sans-serif',
          'system-ui',
          '-apple-system',
          'BlinkMacSystemFont',
          '"Segoe UI"',
          'sans-serif',
        ],
        mono: [
          '"JetBrains Mono"',
          '"SFMono-Regular"',
          'ui-monospace',
          'Menlo',
          'Consolas',
          'monospace',
        ],
      },
      boxShadow: {
        panel: '0 18px 45px -28px rgba(0, 0, 0, 0.8)',
        'glow-lime': '0 0 0 1px rgba(163, 230, 53, 0.25), 0 10px 35px -18px rgba(163, 230, 53, 0.4)',
      },
      backgroundImage: {
        'grid-faint':
          'linear-gradient(rgba(34, 211, 238, 0.035) 1px, transparent 1px), linear-gradient(90deg, rgba(34, 211, 238, 0.035) 1px, transparent 1px)',
      },
      keyframes: {
        'fade-up': {
          '0%': { opacity: '0', transform: 'translateY(6px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        'fade-in': {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        'pulse-soft': {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.45' },
        },
      },
      animation: {
        'fade-up': 'fade-up 320ms ease-out both',
        'fade-in': 'fade-in 240ms ease-out both',
        'pulse-soft': 'pulse-soft 2.2s ease-in-out infinite',
      },
    },
  },
  plugins: [],
};
