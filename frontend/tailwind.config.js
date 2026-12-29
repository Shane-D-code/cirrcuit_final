/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        circuit: {
          // Surfaces
          bg: 'var(--paper)',
          surface: 'var(--paper-warm)',
          card: 'var(--paper)',
          
          // Typography
          text: 'var(--ink)',
          primary: 'var(--ink)',
          secondary: 'var(--ink-secondary)',
          muted: 'var(--muted)',
          
          // Deep/Dark
          deep: '#1A1A1A',
          
          // Pastels
          accent: 'var(--sage)',
          light: 'var(--pink)',
          info: 'var(--cyan)',
          
          // Borders
          border: 'var(--border)',
          borderSoft: 'var(--border-soft)',
          
          // Semantic
          moss: 'var(--success)',
          error: 'var(--danger)',
          neutral: 'var(--muted)',
        },
      },
      fontFamily: {
        body: 'var(--font-body)',
        display: 'var(--font-display)',
        heading: 'var(--font-heading)',
        sans: 'var(--font-body)',
        serif: 'var(--font-display)',
        mono: 'var(--font-mono)',
      },
      fontSize: {
        'hero': 'var(--text-hero)',
        'major': 'var(--text-major)',
        'page': 'var(--text-page)',
        'section': 'var(--text-section)',
        'card': 'var(--text-card)',
        'xs': 'var(--text-xs)',
        'sm': 'var(--text-sm)',
        'base': 'var(--text-body)',
        'lg': 'var(--text-body-lg)',
        'xl': 'var(--text-card)',
        '2xl': 'var(--text-section)',
        '3xl': 'var(--text-page)',
        '4xl': 'var(--text-major)',
        '5xl': 'var(--text-hero)',
      },
      lineHeight: {
        'tight': 'var(--leading-tight)',
        'snug': 'var(--leading-snug)',
        'normal': 'var(--leading-normal)',
        'relaxed': 'var(--leading-relaxed)',
        'loose': 'var(--leading-loose)',
      },
      letterSpacing: {
        'tighter': 'var(--tracking-tighter)',
        'tight': 'var(--tracking-tight)',
        'normal': 'var(--tracking-normal)',
        'wide': 'var(--tracking-wide)',
        'wider': 'var(--tracking-wider)',
        'widest': 'var(--tracking-widest)',
      },
      borderRadius: {
        none: '0px',
        sm: 'var(--radius-sm)',
        DEFAULT: 'var(--radius-md)',
        md: 'var(--radius-md)',
        lg: 'var(--radius-lg)',
        xl: 'var(--radius-xl)',
        pill: 'var(--radius-pill)',
      },
      boxShadow: {
        sm: 'var(--shadow-sm)',
        DEFAULT: 'var(--shadow-md)',
        md: 'var(--shadow-md)',
        lg: 'var(--shadow-lg)',
        card: 'none',
        'card-hover': 'var(--shadow-sm)',
        panel: 'var(--shadow-md)',
      },
      transitionDuration: {
        fast: 'var(--duration-fast)',
        normal: 'var(--duration-normal)',
        slow: 'var(--duration-slow)',
      },
      animation: {
        'fade-in': 'fadeIn 180ms ease-out both',
        'fade-up': 'fadeUp 220ms ease-out both',
        'slide-in': 'slideIn 200ms ease-out both',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        fadeUp: {
          '0%': { opacity: '0', transform: 'translateY(8px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        slideIn: {
          '0%': { transform: 'translateX(-100%)' },
          '100%': { transform: 'translateX(0)' },
        },
      },
      spacing: {
        'xs': 'var(--space-xs)',
        'sm': 'var(--space-sm)',
        'md': 'var(--space-md)',
        'lg': 'var(--space-lg)',
        'xl': 'var(--space-xl)',
        '2xl': 'var(--space-2xl)',
        '3xl': 'var(--space-3xl)',
        '4xl': 'var(--space-4xl)',
      },
    },
  },
  safelist: [
    {
      pattern: /^(bg|border|text|ring|focus-visible:ring)-(circuit)-(info|primary|secondary|accent|moss|error|surface|deep|light|muted|border|borderSoft|text)(\/\d+)?$/,
      variants: ['hover', 'focus', 'focus-visible', 'active', 'disabled', 'group-hover'],
    },
    {
      pattern: /^(badge|feature-card|graph-paper)-(sage|pink|cyan|neutral|ivory)$/,
    },
  ],
  plugins: [],
};
