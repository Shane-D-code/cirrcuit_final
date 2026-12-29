/**
 * CIRCUIT design tokens — Editorial Industrial Intelligence.
 *
 * Central source of truth for the visual identity.
 * Editorial, magazine-inspired industrial intelligence platform.
 *
 * This file mirrors `src/styles/design-tokens.css`. Keep both in sync.
 *
 * Palette (from visual identity spec):
 * - Paper #FFFDF8 — Main page background
 * - Warm Ivory #F8F5ED — Card surfaces
 * - Sage #B9D58F — Primary actions and brand identity
 * - Soft Pink #F2B6C9 — Discovery, highlights and selected features
 * - Cyan #A9DDE0 — Intelligence and analytics
 * - Warm Amber #F2D49A — Activity and attention
 * - Dusty Blue #B8C9E8 — Network and exchange
 * - Terracotta #E6B49B — Industrial materials
 * - Ink #252525 — Primary typography
 * - Muted #68675F — Secondary typography
 */

export const editorial = {
  // Backgrounds
  paper: '#FFFDF8',        // Main page background
  warmPaper: '#F8F5ED',    // Card surfaces
  cream: '#FAF8F3',
  grid: '#E8E3D9',         // Fine graph-paper grid lines

  // Text
  ink: '#252525',          // Primary typography
  inkSecondary: '#4D4D48',
  muted: '#68675F',        // Secondary typography
  mutedLight: '#9B9A92',

  // Feature / pastel colours (with dark variants for text on white)
  sage: '#B9D58F',         // Primary accent, brand identity
  sageDark: '#6A863E',
  sageLight: '#D9E9B5',
  sageLighter: '#F1F6E9',

  pink: '#F2B6C9',         // Discovery, highlights, selected features
  pinkDark: '#B96E8C',
  pinkLight: '#F9DCE5',
  pinkLighter: '#FDF4F7',

  cyan: '#A9DDE0',         // Intelligence and analytics
  cyanDark: '#3E7E8A',
  cyanLight: '#D8EFF0',
  cyanLighter: '#F0F9FA',

  amber: '#F2D49A',        // Activity and attention
  amberDark: '#8A6228',
  amberLight: '#F9E9CD',
  amberLighter: '#FDF7EC',

  dustyBlue: '#B8C9E8',    // Network and exchange
  dustyBlueDark: '#5B73AE',
  dustyBlueLight: '#D7E2F4',
  dustyBlueLighter: '#EEF2FA',

  terracotta: '#E6B49B',   // Industrial materials
  terracottaDark: '#A97458',
  terracottaLight: '#F0D8C8',
  terracottaLighter: '#FBF2EB',

  // Borders
  border: '#E0DBD0',       // Dividers and outlines
  borderSoft: '#EDEBE5',

  // Semantic
  success: '#6A863E',      // Positive and verified states (dark sage)
  successLight: '#D9E9B5',
  warning: '#8A6228',      // Attention and review states (dark amber)
  warningLight: '#F9E9CD',
  error: '#A94E4E',        // Errors and failed states (dark terracotta-red)
  errorLight: 'rgba(169, 78, 78, 0.12)',
  neutral: '#68675F',
} as const;

export const circuit = {
  ...editorial,
  bg: editorial.paper,
  surface: editorial.warmPaper,
  card: editorial.paper,
  deep: '#1A1A1A',
  primary: editorial.sage,      // Brand primary — sage
  accent: editorial.sage,       // Brand accent alias
  light: editorial.pink,        // Legacy alias — soft pink
  info: editorial.cyan,
  text: editorial.ink,
  secondary: editorial.inkSecondary,
  faint: editorial.muted,
  border: editorial.border,
  borderSoft: editorial.borderSoft,
  // Semantic aliases
  moss: editorial.success,
  error: editorial.error,
} as const;

export type CircuitColor = keyof typeof circuit;

/**
 * Chart palette — consistent category colours used across data
 * visualisations (recharts). Never communicate critical status by colour
 * alone; always pair with a label or icon.
 */
export const chartColors = [
  editorial.sage,      // #B9D58F
  editorial.cyan,      // #A9DDE0
  editorial.dustyBlue, // #B8C9E8
  editorial.pink,      // #F2B6C9
  editorial.amber,     // #F2D49A
  editorial.terracotta, // #E6B49B
] as const;

export type ChartColor = (typeof chartColors)[number];

export const typography = {
  // Expressive editorial serif for headlines, section intros, feature titles
  display: '"DM Serif Display", "Georgia", serif',
  heading: '"DM Serif Display", "Georgia", serif',
  // Clean sans-serif for navigation, body, forms, tables, buttons
  sans: 'DM Sans, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
  interface: 'DM Sans, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
  // Monospace sparingly for technical identifiers, measurements, metadata
  mono: '"IBM Plex Mono", ui-monospace, SFMono-Regular, Menlo, Consolas, monospace',
} as const;

export const radii = {
  none: '0px',
  sm: '2px',
  DEFAULT: '4px',
  md: '6px',
  lg: '8px',
  xl: '12px',
  pill: '9999px',
} as const;

export const layout = {
  headerHeight: '64px',
  maxWidth: '1440px',
  contentPadding: '24px',
  sectionGap: '48px',
} as const;

export default circuit;
