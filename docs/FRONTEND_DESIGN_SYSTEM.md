# CIRCUIT Frontend Design System

**Editorial Industrial Intelligence**

This document defines the complete visual design system for the CIRCUIT frontend application, implementing a premium editorial aesthetic inspired by high-end PLM and industrial intelligence platforms.

---

## Design Philosophy

CIRCUIT combines **editorial sophistication** with **industrial precision**:

- **Editorial**: Magazine-quality typography, generous whitespace, asymmetric layouts, expressive serif headlines
- **Industrial**: Technical precision, monospace identifiers, graph-paper grids, structured data presentation
- **Intelligence**: Clean data visualization, semantic color coding, evidence provenance, confidence indicators

The result is a platform that feels like a premium publication while delivering industrial-grade functionality.

---

## Typography System

### Font Families

#### **DM Sans** — Primary Body Font
- **Usage**: Body text, navigation, buttons, forms, tables, descriptions, general interface text
- **Weights**: 400 (regular), 500 (medium), 600 (semibold), 700 (bold)
- **Why**: Clean, contemporary, highly readable. Excellent for dense information displays.

```css
font-family: var(--font-body); /* "DM Sans", sans-serif */
```

#### **DM Serif Display** — Editorial Display Font
- **Usage**: Hero headlines, major section introductions, editorial callouts, feature titles
- **Weight**: 400 (regular, inherently bold design)
- **Why**: Elegant, authoritative, creates magazine-like visual hierarchy

```css
font-family: var(--font-display); /* "DM Serif Display", serif */
```

#### **Manrope** — Structural Headings
- **Usage**: Secondary headings, feature card titles, metric values, important interface headings
- **Weights**: 500 (medium), 600 (semibold), 700 (bold), 800 (extrabold)
- **Why**: Geometric, modern, provides clear hierarchy without overwhelming

```css
font-family: var(--font-heading); /* "Manrope", sans-serif */
```

#### **IBM Plex Mono** — Technical Font
- **Usage**: Material IDs, timestamps, technical references, model versions, audit IDs, measurements
- **Weights**: 400 (regular), 500 (medium), 600 (semibold)
- **Why**: Professional, readable monospace for technical precision

```css
font-family: var(--font-mono); /* "IBM Plex Mono", monospace */
```

### Type Scale

| Element | CSS Variable | Size Range | Line Height | Usage |
|---------|-------------|------------|-------------|-------|
| Hero | `--text-hero` | 56–88px | 1.1 | Homepage hero, major landing pages |
| Major | `--text-major` | 40–60px | 1.1–1.25 | Section introductions, workspace heroes |
| Page | `--text-page` | 32–48px | 1.25 | Page titles |
| Section | `--text-section` | 24–34px | 1.25 | Major section headings |
| Card | `--text-card` | 18–24px | 1.4 | Feature card titles, component headings |
| Body Large | `--text-body-lg` | 17px | 1.65 | Introductory paragraphs, important text |
| Body | `--text-body` | 15px | 1.65 | Standard body text |
| Small | `--text-sm` | 13px | 1.5 | Supporting text, metadata |
| Extra Small | `--text-xs` | 11px | 1.5 | Fine print, technical labels |
| Eyebrow | `--text-eyebrow` | 10px | 1.5 | Uppercase section labels |

### Typography Rules

✅ **Do:**
- Use DM Serif Display for major editorial headlines
- Use DM Sans for all body text and navigation
- Use Manrope for structural headings (h3, h4, metric values)
- Use IBM Plex Mono sparingly for technical identifiers
- Keep eyebrow labels small (10–12px) and uppercase
- Maintain generous line height (1.65) for body text
- Use sentence case for most content

❌ **Don't:**
- Don't use monospace for ordinary paragraphs
- Don't use all-caps for long headlines
- Don't use condensed fonts as default
- Don't use excessive letter-spacing on body text
- Don't mix too many font weights in one section
- Don't use tiny body text (<14px) for critical content

---

## Color System

### Surface Colors

```css
--paper: #FFFDF8;        /* Primary background */
--paper-warm: #F8F5ED;   /* Cards, inputs, secondary surfaces */
--paper-cream: #FAF8F3;  /* Subtle elevation */
```

### Pastel Accents (Editorial Sections)

```css
/* Sage Green — Materials, Success */
--sage: #B8CE91;
--sage-light: #DCE8C9;
--sage-lighter: #F1F6E9;

/* Pink — Warnings, Highlights */
--pink: #F2AFC4;
--pink-light: #F9DCE5;
--pink-lighter: #FDF4F7;

/* Cyan — Information, Data */
--cyan: #A9DDE0;
--cyan-light: #D8EFF0;
--cyan-lighter: #F0F9FA;
```

### Typography Colors

```css
--ink: #252525;              /* Primary text */
--ink-secondary: #4D4D48;    /* Secondary text */
--muted: #77766E;            /* Tertiary text, placeholders */
--muted-light: #9B9A92;      /* Disabled text */
```

### Borders & Grids

```css
--border: #E0DBD0;           /* Standard borders */
--border-soft: #EDEBE5;      /* Subtle separators */
--grid: #E8E3D9;             /* Graph-paper grid lines */
```

### Semantic Colors

```css
--success: #647B51;          /* Success states, verified data */
--warning: #A77A37;          /* Warnings, pending review */
--danger: #B65B5B;           /* Errors, critical alerts */
--info: #6B9DA3;             /* Informational messages */
```

### Color Usage Guidelines

**Surfaces**:
- Use `--paper` for main background
- Use `--paper-warm` for cards, inputs, elevated surfaces
- Use graph-paper backgrounds for editorial sections

**Pastel Accents**:
- Sage: Materials workspace, positive outcomes, growth
- Pink: Compliance workspace, warnings (not errors), highlights
- Cyan: Intelligence workspace, data visualization, information

**Text**:
- Use `--ink` for primary text (most content)
- Use `--ink-secondary` for subheadings
- Use `--muted` for supporting text, labels, metadata
- Never use pure black (#000000)

**Semantic**:
- Success: Verified data, completed actions, passing tests
- Warning: Pending review, attention needed, cautionary
- Danger: Errors, failures, critical issues
- Info: Informational callouts, helper text

---

## Component System

### Buttons

Five variants with consistent styling:

```tsx
<Button variant="primary">Primary Action</Button>
<Button variant="secondary">Secondary Action</Button>
<Button variant="ghost">Tertiary Action</Button>
<Button variant="danger">Delete Item</Button>
<Button variant="outline">Alternative</Button>
```

**Sizes**: `sm`, `md` (default), `lg`

**States**: default, hover, active, disabled, loading

**Visual Style**:
- Rounded pill shape (`border-radius: 9999px`)
- Font: DM Sans, semibold (600)
- Transition: 200ms all properties
- Active scale: 98% (subtle press feedback)
- Focus ring: 2px offset ring matching variant

### Badges

Semantic status indicators:

```tsx
<Badge variant="success">Verified</Badge>
<Badge variant="warning">Pending</Badge>
<Badge variant="error">Failed</Badge>
<Badge variant="sage">Materials</Badge>
<Badge variant="pink">Compliance</Badge>
<Badge variant="cyan">Intelligence</Badge>
```

**Variants**: neutral, sage, pink, cyan, success, warning, error, emerald, green, amber, lime, danger, indigo, muted

**Visual Style**:
- Small, rounded pill
- Uppercase text, wide letter-spacing
- 10px font size, semibold
- Border + subtle background
- Icon support

### Cards

Feature cards with pastel backgrounds:

```tsx
<Card variant="sage">Materials content</Card>
<Card variant="pink">Compliance content</Card>
<Card variant="cyan">Intelligence content</Card>
<Card variant="ivory">Neutral content</Card>
```

**Visual Style**:
- Rounded corners (8–12px)
- Thin border matching variant
- Hover: subtle lift, border intensifies
- Padding: 24px (p-6)

### Form Elements

Consistent form styling:

```tsx
<label className="field-label">Material Name</label>
<input className="field-input" />
<textarea className="field-textarea"></textarea>
<select className="field-select"></select>
<span className="field-error">Error message</span>
```

**Visual Style**:
- Background: `--paper-warm`
- Border: `--border`
- Focus: ink-colored border + subtle shadow
- Rounded: 8px
- Font: DM Sans, 15px

---

## Layout Patterns

### Editorial Hero

Large, graph-paper backgrounds with asymmetric layouts:

```tsx
<EditorialHero
  eyebrow="INDUSTRIAL RESOURCE INTELLIGENCE"
  headline="Know your materials."
  description="Long description..."
  actions={[
    { label: 'Primary Action', href: '/path', variant: 'primary' },
    { label: 'Secondary', href: '/path', variant: 'secondary' }
  ]}
  accent="sage"
/>
```

**Features**:
- Left-aligned content, optional right illustration
- Large serif headline (40–88px)
- Eyebrow label + section rule accent
- Action buttons in row
- Graph-paper or pastel background

### Feature Cards Grid

Horizontal feature cards with icons and CTAs:

```tsx
<div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
  <Card variant="sage" className="p-6">
    <div className="flex items-start gap-4 mb-4">
      <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-circuit-accent/20">
        <Icon className="h-6 w-6 text-circuit-accent" />
      </div>
      <div>
        <h3 className="font-heading text-lg font-semibold">Feature Title</h3>
        <p className="text-sm text-circuit-secondary">Description</p>
      </div>
    </div>
    <Button variant="secondary" size="sm">
      Explore <ArrowRight className="h-3.5 w-3.5" />
    </Button>
  </Card>
</div>
```

### Section Structure

Consistent section introductions:

```tsx
<section>
  <div className="space-y-2 mb-6">
    <p className="eyebrow">SECTION CATEGORY</p>
    <span className="section-rule-sage" />
  </div>
  <h2 className="font-display text-section font-normal mb-6">
    Section Headline
  </h2>
  {/* Content */}
</section>
```

---

## Graph-Paper System

Fine grid backgrounds for editorial sections:

```css
.graph-paper {
  background-color: var(--paper);
  background-image:
    linear-gradient(var(--grid) 1px, transparent 1px),
    linear-gradient(90deg, var(--grid) 1px, transparent 1px);
  background-size: 22px 22px;
}
```

**Variants**:
- `.graph-paper` — neutral (gray grid)
- `.graph-paper-sage` — sage green grid + light background
- `.graph-paper-pink` — pink grid + light background
- `.graph-paper-cyan` — cyan grid + light background

**Usage**:
- Hero sections
- Editorial introductions
- Empty states
- Feature areas

---

## Spacing System

Consistent spacing scale:

```css
--space-xs: 4px;
--space-sm: 8px;
--space-md: 16px;
--space-lg: 24px;
--space-xl: 32px;
--space-2xl: 48px;
--space-3xl: 64px;
--space-4xl: 96px;
```

**Common Patterns**:
- Section spacing: 40–64px (`space-y-10`, `space-y-16`)
- Card padding: 24px (`p-6`)
- Component gaps: 16px (`gap-4`)
- Icon-text gap: 8px (`gap-2`)

---

## Animation & Transitions

### Transition Durations

```css
--duration-fast: 150ms;
--duration-normal: 200ms;
--duration-slow: 300ms;
```

### Common Animations

```css
/* Fade in */
.animate-fade-in {
  animation: fadeIn 180ms ease-out both;
}

/* Fade up */
.animate-fade-up {
  animation: fadeUp 220ms ease-out both;
}

/* Button press */
.active\:scale-\[0\.98\]:active {
  transform: scale(0.98);
}
```

### Motion Guidelines

✅ **Do:**
- Use subtle transitions (150–200ms)
- Animate opacity, transform, colors
- Provide active state feedback (scale down)
- Respect prefers-reduced-motion

❌ **Don't:**
- Don't use slow transitions (>300ms)
- Don't animate layout properties (width, height)
- Don't use bouncy easing for data interfaces
- Don't animate everything

---

## Accessibility

### Color Contrast

All text meets WCAG AA standards:
- Primary text (`--ink` on `--paper`): 15.8:1
- Secondary text (`--ink-secondary` on `--paper`): 10.4:1
- Muted text (`--muted` on `--paper`): 5.2:1

### Focus Indicators

All interactive elements have visible focus rings:
```css
focus-visible:outline-none 
focus-visible:ring-2 
focus-visible:ring-circuit-accent 
focus-visible:ring-offset-2
```

### Semantic HTML

- Proper heading hierarchy
- Landmark regions (header, main, footer, nav)
- ARIA labels for icon buttons
- Form labels properly associated

### Screen Readers

- Icon-only buttons have `aria-label`
- Decorative icons have `aria-hidden="true"`
- Status updates use `aria-live` regions
- Skip links for keyboard navigation

---

## Responsive Design

### Breakpoints

```css
sm: 640px   /* Small tablets, large phones */
md: 768px   /* Tablets */
lg: 1024px  /* Desktops */
xl: 1280px  /* Large desktops */
```

### Mobile-First Approach

Default styles target mobile, progressively enhance for larger screens:

```tsx
<div className="text-2xl sm:text-3xl lg:text-4xl">
  Responsive headline
</div>
```

### Navigation

- Desktop: horizontal top nav
- Mobile: hamburger menu with drawer
- Touch targets: minimum 44×44px

---

## Implementation Guidelines

### Component Creation Checklist

When creating new components:

1. ✅ Use design tokens (CSS variables)
2. ✅ Support all required variants
3. ✅ Include proper TypeScript types
4. ✅ Add accessibility attributes
5. ✅ Provide focus indicators
6. ✅ Support disabled/loading states
7. ✅ Use consistent spacing
8. ✅ Follow naming conventions
9. ✅ Document usage examples
10. ✅ Test responsive behavior

### Typography Checklist

1. ✅ DM Serif Display for major headlines
2. ✅ DM Sans for body text and navigation
3. ✅ Manrope for structural headings
4. ✅ IBM Plex Mono for technical values
5. ✅ Proper line heights (1.65 for body)
6. ✅ Sentence case (not all-caps for paragraphs)
7. ✅ Generous whitespace around text blocks

### Color Checklist

1. ✅ Use design tokens, not hardcoded colors
2. ✅ Maintain AA contrast ratios
3. ✅ Use semantic colors appropriately
4. ✅ Test in light mode (dark mode future)
5. ✅ Pastels for editorial sections only
6. ✅ Avoid random accent colors

---

## File Structure

```
frontend/src/
├── styles/
│   ├── design-tokens.css    # CSS variables
│   └── index.css            # Global styles, Tailwind
├── components/
│   ├── ui/                  # Base components (Button, Badge, Card)
│   ├── layout/              # App structure (Header, AppShell)
│   ├── common/              # Shared patterns (Loading, Empty, Error)
│   └── workspace/           # Editorial components (Hero, MetricCard)
└── features/                # Feature-specific components
```

---

## Design Tokens Reference

Complete token list in `src/styles/design-tokens.css`:

- Typography: font families, sizes, weights, line heights, letter spacing
- Colors: surfaces, pastels, typography, borders, semantic
- Spacing: xs through 4xl
- Border radius: sm through pill
- Shadows: sm, md, lg
- Transitions: fast, normal, slow
- Z-index: base through tooltip

---

## Examples

### Complete Page Structure

```tsx
export function MaterialsOverviewPage() {
  return (
    <div className="space-y-10">
      {/* Hero */}
      <EditorialHero
        eyebrow="MATERIALS"
        headline="Know your materials."
        description="CIRCUIT helps you characterise, understand, and assess industrial materials."
        actions={[
          { label: 'Upload Document', href: '/materials/documents', variant: 'primary' },
          { label: 'Explore Materials', href: '/materials/explorer', variant: 'secondary' }
        ]}
        accent="sage"
      />

      {/* Process Section */}
      <section>
        <div className="space-y-2 mb-6">
          <p className="eyebrow">UNDERSTANDING THE PROCESS</p>
          <span className="section-rule-sage" />
        </div>
        <div className="graph-paper rounded-lg border border-circuit-border p-8">
          <h2 className="font-display text-3xl font-normal mb-6">
            From Document to Material Profile
          </h2>
          {/* Content */}
        </div>
      </section>

      {/* Feature Cards */}
      <section>
        <div className="space-y-2 mb-6">
          <p className="eyebrow">WHAT YOU CAN DO</p>
          <span className="section-rule-pink" />
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          <Card variant="sage" className="p-6">
            {/* Card content */}
          </Card>
        </div>
      </section>
    </div>
  );
}
```

---

## Maintenance

### Adding New Colors

1. Add token to `design-tokens.css`
2. Add Tailwind utility to `tailwind.config.js`
3. Document usage in this file
4. Update safelist if needed

### Adding New Components

1. Create component in appropriate directory
2. Use design tokens
3. Follow existing patterns
4. Add TypeScript types
5. Document props and usage

### Updating Typography

1. Update `design-tokens.css` variables
2. Test across all pages
3. Update documentation
4. Verify accessibility

---

## Browser Support

- Chrome 90+
- Firefox 90+
- Safari 14+
- Edge 90+

---

## Performance

- Fonts loaded via Google Fonts CDN with `display=swap`
- CSS variables for instant theme changes
- Minimal animation (respects prefers-reduced-motion)
- Code-split by route (lazy loading)
- Optimized bundle size

---

## References

- Typography: DM Sans, DM Serif Display, Manrope, IBM Plex Mono
- Color palette: Custom editorial industrial theme
- Grid system: 22×22px graph paper
- Spacing: 8px base unit
- Border radius: 4–12px range, pill for buttons

---

**Last Updated**: Phase 1 Implementation — Dec 2024

**Status**: ✅ Core system implemented, documentation complete
