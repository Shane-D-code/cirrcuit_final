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
          primary: 'var(--sage)',
          secondary: 'var(--ink-secondary)',
          muted: 'var(--muted)',
          
          // Deep/Dark
          deep: '#1A1A1A',
          
          // Primary brand - Sage
          sage: 'var(--sage)',
          sageDark: 'var(--sage-dark)',
          sageLight: 'var(--sage-light)',
          sageLighter: 'var(--sage-lighter)',

          // Soft Pink
          pink: 'var(--pink)',
          pinkDark: 'var(--pink-dark)',
          pinkLight: 'var(--pink-light)',
          pinkLighter: 'var(--pink-lighter)',

          // Cyan
          cyan: 'var(--cyan)',
          cyanDark: 'var(--cyan-dark)',
          cyanLight: 'var(--cyan-light)',
          cyanLighter: 'var(--cyan-lighter)',

          // Warm Amber
          amber: 'var(--amber)',
          amberDark: 'var(--amber-dark)',
          amberLight: 'var(--amber-light)',
          amberLighter: 'var(--amber-lighter)',

          // Dusty Blue
          dustyBlue: 'var(--dusty-blue)',
          dustyBlueDark: 'var(--dusty-blue-dark)',
          dustyBlueLight: 'var(--dusty-blue-light)',
          dustyBlueLighter: 'var(--dusty-blue-lighter)',

          // Terracotta
          terracotta: 'var(--terracotta)',
          terracottaDark: 'var(--terracotta-dark)',
          terracottaLight: 'var(--terracotta-light)',
          terracottaLighter: 'var(--terracotta-lighter)',

          // Brand aliases
          accent: 'var(--sage)',
          light: 'var(--pink)',
          info: 'var(--cyan)',
          ink: 'var(--ink)',
          faint: 'var(--muted-light)',
          raised: 'var(--paper-warm)',
          void: 'var(--paper)',
          borderStrong: 'var(--border)',
          emerald: 'var(--sage)',
          lime: 'var(--sage)',

          // Borders
          border: 'var(--border)',
          borderSoft: 'var(--border-soft)',

          // Semantic
          moss: 'var(--success)',
          success: 'var(--success)',
          successLight: 'var(--success-light)',
          warning: 'var(--warning)',
          warningLight: 'var(--warning-light)',
          error: 'var(--error)',
          errorLight: 'var(--error-light)',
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
      pattern: /^(bg|border|text|ring|focus-visible:ring|divide)-(circuit)-(sage|sage-dark|sage-light|sage-lighter|pink|pink-dark|pink-light|pink-lighter|cyan|cyan-dark|cyan-light|cyan-lighter|amber|amber-dark|amber-light|amber-lighter|dusty-blue|dusty-blue-dark|dusty-blue-light|dusty-blue-lighter|terracotta|terracotta-dark|terracotta-light|terracotta-lighter|accent|light|info|primary|secondary|muted|moss|success|success-light|warning|warning-light|error|error-light|neutral|surface|deep|border|borderSoft|card|text)(\/\d+)?$/,
      variants: ['hover', 'focus', 'focus-visible', 'active', 'disabled', 'group-hover'],
    },
    {
      pattern: /^(badge|feature-card|graph-paper)-(sage|pink|cyan|amber|dusty-blue|terracotta|neutral|ivory)$/,
    },
  ],
  plugins: [],
};
