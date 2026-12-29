# CIRCUIT Frontend — Quick Start Guide

**New Editorial Design System**

---

## For Developers: 5-Minute Overview

### What Changed

✅ **Typography**: DM Sans, DM Serif Display, Manrope, IBM Plex Mono  
✅ **Colors**: Warm white backgrounds, sage/pink/cyan pastels  
✅ **Components**: Button, Badge, Card redesigned  
✅ **Layout**: Editorial hero sections, graph-paper backgrounds  

### What Stayed the Same

✅ All routes work  
✅ All APIs intact  
✅ All features functional  
✅ Zero breaking changes  

---

## Using the New Design System

### Typography

```tsx
// Hero headlines (editorial serif)
<h1 className="font-display text-major">Know your materials.</h1>

// Section headings (editorial serif)
<h2 className="font-display text-section">Section Title</h2>

// Component headings (geometric sans)
<h3 className="font-heading text-lg font-semibold">Feature Name</h3>

// Body text (clean sans - usually default)
<p className="font-body text-base">Paragraph text</p>

// Technical IDs (monospace)
<span className="font-mono text-sm">MAT-001-XJ</span>

// Eyebrow labels (small uppercase)
<p className="eyebrow">MATERIALS WORKSPACE</p>
```

### Colors

```tsx
// Backgrounds
<div className="bg-circuit-bg">         // Warm white
<div className="bg-circuit-surface">    // Card background

// Text
<p className="text-circuit-text">       // Primary
<p className="text-circuit-secondary">  // Secondary
<p className="text-circuit-muted">      // Muted

// Accents
<span className="text-circuit-accent">  // Sage green
<span className="text-circuit-light">   // Pink
<span className="text-circuit-info">    // Cyan
```

### Components

```tsx
// Buttons
<Button variant="primary">Primary</Button>
<Button variant="secondary">Secondary</Button>
<Button variant="ghost">Tertiary</Button>

// Badges
<Badge variant="success">Verified</Badge>
<Badge variant="warning">Pending</Badge>
<Badge variant="sage">Materials</Badge>

// Cards
<Card variant="sage" className="p-6">
  Content
</Card>
```

### Editorial Hero

```tsx
<EditorialHero
  eyebrow="WORKSPACE NAME"
  headline="Compelling headline."
  description="Detailed description..."
  actions={[
    { label: 'Primary', href: '/path', variant: 'primary' },
    { label: 'Secondary', href: '/path', variant: 'secondary' }
  ]}
  accent="sage"
/>
```

### Section Structure

```tsx
<section className="space-y-6">
  {/* Eyebrow + Section Rule */}
  <div className="space-y-2">
    <p className="eyebrow">SECTION CATEGORY</p>
    <span className="section-rule-sage" />
  </div>

  {/* Heading */}
  <h2 className="font-display text-section">
    Section Headline
  </h2>

  {/* Content */}
  <div className="space-y-4">
    <!-- Your content -->
  </div>
</section>
```

### Graph-Paper Backgrounds

```tsx
<div className="graph-paper rounded-lg border border-circuit-border p-8">
  Content with neutral grid background
</div>

<div className="graph-paper-sage rounded-lg border border-circuit-accent p-8">
  Content with sage grid + light background
</div>

<div className="graph-paper-pink rounded-lg border border-circuit-light p-8">
  Content with pink grid + light background
</div>
```

---

## Design Tokens

All design decisions are in **CSS variables**:

### Typography
```css
var(--font-body)      /* DM Sans */
var(--font-display)   /* DM Serif Display */
var(--font-heading)   /* Manrope */
var(--font-mono)      /* IBM Plex Mono */

var(--text-hero)      /* 56-88px responsive */
var(--text-major)     /* 40-60px responsive */
var(--text-page)      /* 32-48px responsive */
var(--text-section)   /* 24-34px responsive */
```

### Colors
```css
var(--paper)          /* #FFFDF8 warm white */
var(--sage)           /* #B8CE91 green */
var(--pink)           /* #F2AFC4 pink */
var(--cyan)           /* #A9DDE0 cyan */
var(--ink)            /* #252525 charcoal */
var(--muted)          /* #77766E muted */
```

### Spacing
```css
var(--space-xs)       /* 4px */
var(--space-sm)       /* 8px */
var(--space-md)       /* 16px */
var(--space-lg)       /* 24px */
var(--space-xl)       /* 32px */
var(--space-2xl)      /* 48px */
```

---

## File Locations

**Design Tokens**: `src/styles/design-tokens.css`  
**Global Styles**: `src/styles/index.css`  
**Tailwind Config**: `tailwind.config.js`  

**Components**:
- `src/components/ui/` — Base (Button, Badge, Card)
- `src/components/layout/` — Structure (Header, AppShell)
- `src/components/workspace/` — Editorial (Hero, MetricCard)

**Documentation**:
- `docs/FRONTEND_DESIGN_SYSTEM.md` — Complete guide
- `docs/FRONTEND_TYPOGRAPHY_SYSTEM.md` — Font reference
- `docs/FRONTEND_TRANSFORMATION_REPORT.md` — Technical details

---

## Common Patterns

### Metric Card

```tsx
<Card className="p-6">
  <span className="font-mono text-xs uppercase tracking-wider text-circuit-muted block mb-2">
    Total Materials
  </span>
  <div className="font-heading text-4xl font-bold">
    1,247
  </div>
  <p className="font-body text-sm text-circuit-secondary mt-1">
    +12% this month
  </p>
</Card>
```

### Feature Card

```tsx
<Card variant="sage" className="p-6">
  <div className="flex items-start gap-4 mb-4">
    <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-circuit-accent/20">
      <Icon className="h-6 w-6 text-circuit-accent" />
    </div>
    <div className="flex-1">
      <h3 className="font-heading text-lg font-semibold mb-2">
        Feature Title
      </h3>
      <p className="font-body text-sm text-circuit-secondary">
        Description text
      </p>
    </div>
  </div>
  <Button variant="secondary" size="sm">
    Learn More <ArrowRight className="h-3.5 w-3.5" />
  </Button>
</Card>
```

### Empty State

```tsx
<div className="text-center py-12">
  <div className="inline-flex h-16 w-16 items-center justify-center rounded-full bg-circuit-accent/10 mb-4">
    <Icon className="h-8 w-8 text-circuit-accent" />
  </div>
  <h3 className="font-heading text-xl font-semibold mb-2">
    No materials yet
  </h3>
  <p className="font-body text-sm text-circuit-secondary max-w-md mx-auto mb-6">
    Your material library starts here. Add a material or upload a document.
  </p>
  <div className="flex gap-3 justify-center">
    <Button variant="primary">Add Material</Button>
    <Button variant="secondary">Upload Document</Button>
  </div>
</div>
```

---

## Checklist for New Components

When creating components:

- [ ] Use design tokens (CSS variables)
- [ ] Font: DM Sans for body, Manrope for headings
- [ ] Colors: Use `circuit-*` utilities
- [ ] Spacing: Use design token spacing
- [ ] Rounded corners: `rounded-lg` for cards
- [ ] Transitions: 200ms standard
- [ ] Focus rings: `focus-visible:ring-2`
- [ ] Accessibility: ARIA labels, semantic HTML
- [ ] TypeScript: Proper prop types
- [ ] Responsive: Mobile-first approach

---

## Build Commands

```bash
# Development
npm run dev              # Start dev server (port 5173)
npm run typecheck        # Check TypeScript
npm run lint             # Run ESLint (zero warnings)

# Production
npm run build            # Build for production
npm run preview          # Preview production build

# Testing
npm run test             # Run unit tests
npm run test:watch       # Watch mode
```

---

## Current Status

✅ TypeScript: 0 errors  
✅ ESLint: 0 warnings  
✅ Build: Passing  
✅ Dev Server: Running  
✅ All Routes: Accessible  
✅ Documentation: Complete  

---

## Need Help?

**Documentation**:
- Design system: `docs/FRONTEND_DESIGN_SYSTEM.md`
- Typography: `docs/FRONTEND_TYPOGRAPHY_SYSTEM.md`
- Transformation report: `docs/FRONTEND_TRANSFORMATION_REPORT.md`

**Key Files**:
- Design tokens: `src/styles/design-tokens.css`
- Global styles: `src/styles/index.css`
- Components: `src/components/`

**Examples**:
- Look at `MaterialsOverviewPage.tsx`
- Look at `ComplianceOverviewPage.tsx`
- Look at `EditorialHero.tsx`

---

## Quick Wins

**Make a headline editorial**:
```tsx
<h1 className="font-display text-major">Your Headline</h1>
```

**Add a pastel card**:
```tsx
<Card variant="sage" className="p-6">Content</Card>
```

**Use the graph-paper background**:
```tsx
<div className="graph-paper p-8">Content</div>
```

**Add an eyebrow label**:
```tsx
<p className="eyebrow">SECTION NAME</p>
<span className="section-rule-sage" />
```

---

**Last Updated**: December 2024  
**Status**: ✅ Ready to Use
