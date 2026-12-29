/**
 * CIRCUIT design tokens — Editorial Industrial Intelligence.
 *
 * Central source of truth for the visual identity.
 * Editorial, magazine-inspired industrial intelligence platform.
 *
 * Palette (from PLM editorial reference):
 * - Paper #FFFDF8 — Main page background
 * - Warm paper #F8F5ED — Secondary surfaces
 * - Grid #E8E3D9 — Fine graph-paper grid lines
 * - Sage #B8CE91 — Feature backgrounds
 * - Soft pink #F2AFC4 — Highlights and feature panels
 * - Muted cyan #A9DDE0 — Secondary feature panels
 * - Dark ink #252525 — Primary typography
 * - Muted ink #68675F — Secondary typography
 * - Border #D8D3C9 — Dividers and outlines
 * - Moss #647B51 — Positive and verified states
 * - Error #B65B5B — Errors and critical warnings
 */

export const editorial = {
  // Backgrounds
  paper: '#FFFDF8',        // Main page background
  warmPaper: '#F8F5ED',    // Secondary surfaces
  grid: '#E8E3D9',         // Fine graph-paper grid lines

  // Text
  ink: '#252525',          // Primary typography
  mutedInk: '#68675F',     // Secondary typography

  // Feature / pastel colours
  sage: '#B8CE91',         // Feature backgrounds, primary accent
  pink: '#F2AFC4',         // Highlights and feature panels
  cyan: '#A9DDE0',         // Secondary feature panels

  // Borders
  border: '#D8D3C9',       // Dividers and outlines

  // Semantic
  moss: '#647B51',         // Positive and verified states
  error: '#B65B5B',        // Errors and critical warnings
  neutral: '#68675F',
} as const;

export const circuit = {
  ...editorial,
  bg: editorial.paper,
  surface: editorial.warmPaper,
  deep: editorial.ink,
  primary: editorial.ink,
  accent: editorial.sage,
  light: editorial.pink,
  info: editorial.cyan,
  text: editorial.ink,
  secondary: editorial.mutedInk,
  faint: editorial.mutedInk,
  border: editorial.border,
  borderSoft: '#EDEBE5',
} as const;

export type CircuitColor = keyof typeof circuit;

export const typography = {
  // Expressive editorial serif for headlines, section intros, feature titles
  display: '"DM Serif Display", "Georgia", serif',
  heading: '"DM Serif Display", "Georgia", serif',
  // Clean sans-serif for navigation, body, forms, tables, buttons
  sans: 'Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
  interface: 'Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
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
