# CIRCUIT Typography System

**Complete Font Hierarchy & Usage Guide**

---

## Font Stack

### 1. DM Sans — Primary Body Font

**Usage**: Body text, navigation, buttons, forms, tables, lists, descriptions, metadata

**Loaded Weights**: 100–1000 (variable font)  
**Common Weights**: 400 (regular), 500 (medium), 600 (semibold), 700 (bold)

**CSS**:
```css
font-family: var(--font-body); /* "DM Sans", sans-serif */
```

**Example Usage**:
```tsx
<p className="font-body text-base">
  Standard body text using DM Sans at 15px with 1.65 line height.
</p>

<button className="font-body font-semibold">
  Button Text
</button>

<nav className="font-body text-sm">
  Navigation Item
</nav>
```

**Character Set**: Latin Extended, supports most European languages

---

### 2. DM Serif Display — Editorial Headlines

**Usage**: Hero headlines, major section introductions, editorial callouts, landing page titles

**Loaded Weights**: 400 (regular, inherently bold design)  
**Style**: Regular + Italic

**CSS**:
```css
font-family: var(--font-display); /* "DM Serif Display", serif */
```

**Example Usage**:
```tsx
<h1 className="font-display text-major font-normal leading-tight tracking-tighter">
  Know your materials.
</h1>

<h2 className="font-display text-section font-normal">
  From Document to Material Profile
</h2>

<div className="font-display text-page italic">
  Editorial callout text
</div>
```

**Visual Character**:
- High contrast serifs
- Elegant, refined
- Magazine-quality presence
- Use at large sizes (32px+)

**When NOT to Use**:
- Dense technical information
- Small sizes (<24px)
- Tables or data grids
- Form labels

---

### 3. Manrope — Structural Headings

**Usage**: Secondary headings (h3, h4), feature card titles, metric values, important interface labels

**Loaded Weights**: 200–800  
**Common Weights**: 500 (medium), 600 (semibold), 700 (bold), 800 (extrabold)

**CSS**:
```css
font-family: var(--font-heading); /* "Manrope", sans-serif */
```

**Example Usage**:
```tsx
<h3 className="font-heading text-lg font-semibold">
  Feature Card Title
</h3>

<h4 className="font-heading text-base font-semibold">
  Component Heading
</h4>

<div className="font-heading text-2xl font-bold">
  <span className="text-4xl">42</span>
  <span className="text-sm font-medium">Materials</span>
</div>
```

**Visual Character**:
- Geometric sans-serif
- Modern, clean
- Good for hierarchy
- Readable at all sizes

**Use Cases**:
- Metric values in cards
- Feature section titles
- Component headings
- Sub-navigation labels

---

### 4. IBM Plex Mono — Technical Precision

**Usage**: Material IDs, timestamps, technical references, model versions, audit IDs, measurements, code

**Loaded Weights**: 100–700  
**Common Weights**: 400 (regular), 500 (medium), 600 (semibold)  
**Style**: Regular + Italic

**CSS**:
```css
font-family: var(--font-mono); /* "IBM Plex Mono", monospace */
```

**Example Usage**:
```tsx
<span className="font-mono text-sm">
  MAT-001-XJ-2024
</span>

<time className="font-mono text-xs text-circuit-muted">
  2024-12-15T14:30:00Z
</time>

<code className="font-mono text-xs bg-circuit-surface px-2 py-1 rounded">
  v2.3.1
</code>

<div className="font-mono text-xs uppercase tracking-wider">
  AUDIT-7892
</div>
```

**Visual Character**:
- Professional monospace
- Readable, not cramped
- Good for technical precision
- Clear distinction from body text

**When to Use**:
- Material identifiers
- Technical IDs
- Timestamps
- Version numbers
- Measurement values
- Eyebrow labels (small uppercase)

**When NOT to Use**:
- Ordinary paragraphs
- Headings
- Navigation
- Button labels
- Long text blocks

---

## Typography Scale

### Responsive Sizing

All major sizes use CSS `clamp()` for fluid scaling:

```css
--text-hero: clamp(3.5rem, 7vw, 5.5rem);       /* 56–88px */
--text-major: clamp(2.5rem, 5vw, 3.75rem);     /* 40–60px */
--text-page: clamp(2rem, 4vw, 3rem);           /* 32–48px */
--text-section: clamp(1.5rem, 3vw, 2.125rem);  /* 24–34px */
--text-card: clamp(1.125rem, 2vw, 1.5rem);     /* 18–24px */
```

### Complete Scale

| Token | CSS Var | Min Size | Max Size | Use Case |
|-------|---------|----------|----------|----------|
| hero | `--text-hero` | 56px | 88px | Homepage hero, landing pages |
| major | `--text-major` | 40px | 60px | Workspace heroes, section intros |
| page | `--text-page` | 32px | 48px | Page titles |
| section | `--text-section` | 24px | 34px | Major section headings |
| card | `--text-card` | 18px | 24px | Feature card titles |
| lg | `--text-body-lg` | 17px | 17px | Intro paragraphs, important text |
| base | `--text-body` | 15px | 15px | Standard body text |
| sm | `--text-sm` | 13px | 13px | Supporting text, metadata |
| xs | `--text-xs` | 11px | 11px | Fine print, technical labels |
| eyebrow | `--text-eyebrow` | 10px | 10px | Uppercase section labels |

---

## Hierarchy Patterns

### Editorial Page Structure

```tsx
<div className="space-y-10">
  {/* Hero Section */}
  <section>
    <p className="eyebrow">WORKSPACE NAME</p>
    <span className="section-rule-sage" />
    <h1 className="font-display text-major mt-4 mb-6">
      Compelling Editorial Headline
    </h1>
    <p className="font-body text-lg text-circuit-secondary">
      Introductory paragraph with slightly larger text for readability.
    </p>
  </section>

  {/* Content Section */}
  <section>
    <p className="eyebrow">SECTION CATEGORY</p>
    <span className="section-rule-pink" />
    <h2 className="font-display text-section mt-4 mb-6">
      Section Headline
    </h2>
    <p className="font-body text-base">
      Standard body text paragraph.
    </p>
  </section>

  {/* Feature Card */}
  <div className="feature-card-sage p-6">
    <h3 className="font-heading text-lg font-semibold mb-2">
      Feature Title
    </h3>
    <p className="font-body text-sm text-circuit-secondary">
      Feature description text.
    </p>
  </div>
</div>
```

### Data Display Structure

```tsx
<div className="space-y-4">
  {/* Metric Card */}
  <div className="card-base p-6">
    <span className="font-mono text-xs uppercase tracking-wider text-circuit-muted">
      Total Materials
    </span>
    <div className="font-heading text-4xl font-bold mt-2">
      1,247
    </div>
    <p className="font-body text-sm text-circuit-secondary mt-1">
      Verified profiles
    </p>
  </div>

  {/* Technical Data */}
  <div>
    <label className="field-label">Material ID</label>
    <span className="font-mono text-sm">MAT-001-XJ-2024</span>
  </div>

  {/* Status Badge */}
  <Badge variant="success">
    <span className="font-body text-[10px] font-semibold uppercase tracking-widest">
      Verified
    </span>
  </Badge>
</div>
```

---

## Line Height Guidelines

### Tight (1.1) — Display Headlines

```tsx
<h1 className="leading-tight">
  Large editorial headline with tight leading for visual impact
</h1>
```

**Use for**: Hero headlines, major display text  
**Font**: DM Serif Display at large sizes

### Snug (1.25) — Section Headings

```tsx
<h2 className="leading-snug">
  Section headline with snug leading
</h2>
```

**Use for**: Section headings, feature titles  
**Font**: DM Serif Display, Manrope

### Normal (1.5) — Interface Text

```tsx
<div className="leading-normal">
  Interface labels, buttons, navigation
</div>
```

**Use for**: UI components, short text  
**Font**: DM Sans, Manrope

### Relaxed (1.65) — Body Text

```tsx
<p className="leading-relaxed">
  Body paragraphs with generous line height for comfortable reading over
  multiple lines.
</p>
```

**Use for**: Body paragraphs, descriptions  
**Font**: DM Sans (default for body text)

### Loose (1.8) — Dense Information

```tsx
<div className="leading-loose text-sm">
  Dense technical information or small text that needs extra breathing room.
</div>
```

**Use for**: Small text blocks, technical documentation  
**Font**: DM Sans, IBM Plex Mono

---

## Letter Spacing Guidelines

### Tighter (-0.02em) — Large Display

```tsx
<h1 className="tracking-tighter">
  Hero Headline
</h1>
```

**Use for**: Large serif headlines (>48px)  
**Font**: DM Serif Display

### Tight (-0.015em) — Headings

```tsx
<h2 className="tracking-tight">
  Section Heading
</h2>
```

**Use for**: Section headings (24–48px)  
**Font**: DM Serif Display

### Normal (0) — Default

```tsx
<p className="tracking-normal">
  Standard text with default letter spacing
</p>
```

**Use for**: Body text, most interface elements  
**Font**: DM Sans, Manrope

### Wide (0.025em) — Subtle Expansion

```tsx
<span className="tracking-wide">
  Slightly expanded text
</span>
```

**Use for**: Button labels, navigation items

### Wider (0.08em) — Labels

```tsx
<span className="tracking-wider uppercase">
  Section Label
</span>
```

**Use for**: Small uppercase labels  
**Font**: DM Sans

### Widest (0.18em) — Eyebrows

```tsx
<p className="eyebrow tracking-widest">
  INDUSTRIAL INTELLIGENCE
</p>
```

**Use for**: Eyebrow labels (10–12px uppercase)  
**Font**: DM Sans, IBM Plex Mono

---

## Font Weight Guidelines

### DM Sans Weights

- **400 (Regular)**: Body text, most interface text
- **500 (Medium)**: Slight emphasis, sub-labels
- **600 (Semibold)**: Buttons, navigation, strong labels
- **700 (Bold)**: Important emphasis

### Manrope Weights

- **500 (Medium)**: Light headings
- **600 (Semibold)**: Most headings
- **700 (Bold)**: Important headings
- **800 (Extrabold)**: Metric values, hero numbers

### DM Serif Display Weight

- **400 (Regular)**: All usage (font is inherently bold)

### IBM Plex Mono Weights

- **400 (Regular)**: Most technical text
- **500 (Medium)**: Emphasized technical text
- **600 (Semibold)**: Important IDs, highlighted values

---

## Responsive Typography

### Mobile (<640px)

```tsx
<h1 className="text-3xl sm:text-4xl lg:text-major">
  Responsive Headline
</h1>

<p className="text-sm sm:text-base">
  Responsive body text
</p>
```

### Tablet (640–1024px)

Moderate sizes, balanced for touch interfaces

### Desktop (>1024px)

Full scale, generous whitespace

---

## Accessibility

### Minimum Sizes

- Body text: 15px (base)
- Supporting text: 13px (sm) minimum
- Fine print: 11px (xs) acceptable for metadata

### Contrast Requirements

All text meets WCAG AA:
- Primary text (`--ink` on `--paper`): 15.8:1 ✅
- Secondary text: 10.4:1 ✅
- Muted text: 5.2:1 ✅

### Readable Line Length

- Optimal: 50–75 characters per line
- Maximum: 90 characters per line
- Use `max-w-2xl` or `max-w-prose` for body text

---

## Common Patterns

### Eyebrow + Headline

```tsx
<div className="space-y-2 mb-6">
  <p className="eyebrow">MATERIALS WORKSPACE</p>
  <span className="section-rule-sage" />
</div>
<h2 className="font-display text-section font-normal mb-6">
  Know your materials.
</h2>
```

### Metric Display

```tsx
<div>
  <span className="font-mono text-xs uppercase tracking-wider text-circuit-muted block mb-2">
    Active Materials
  </span>
  <div className="font-heading text-4xl font-bold">
    1,247
  </div>
  <p className="font-body text-sm text-circuit-secondary mt-1">
    +12% this month
  </p>
</div>
```

### Technical Label

```tsx
<div className="space-y-1">
  <label className="field-label">Material ID</label>
  <span className="font-mono text-sm text-circuit-text">
    MAT-001-XJ-2024
  </span>
</div>
```

### Status with Badge

```tsx
<div className="flex items-center gap-2">
  <span className="font-body text-sm text-circuit-text">Status:</span>
  <Badge variant="success">
    <span className="font-body">Verified</span>
  </Badge>
</div>
```

---

## Anti-Patterns (Don't Do This)

❌ **Don't use monospace for paragraphs**
```tsx
<p className="font-mono">Long paragraph of body text...</p>
```

❌ **Don't use all-caps for long headlines**
```tsx
<h1 className="uppercase">VERY LONG HEADLINE THAT IS HARD TO READ</h1>
```

❌ **Don't mix too many fonts in one component**
```tsx
<div>
  <span className="font-display">Title</span>
  <span className="font-mono">ID</span>
  <span className="font-heading">Value</span>
  <!-- Too busy! -->
</div>
```

❌ **Don't use display font for small text**
```tsx
<p className="font-display text-xs">Small serif text is hard to read</p>
```

❌ **Don't use tight letter-spacing on body text**
```tsx
<p className="tracking-tighter">Body text needs breathing room</p>
```

---

## Font Loading Performance

### Optimization

Fonts load via Google Fonts CDN with `display=swap`:

```css
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:...');
```

**Benefits**:
- Fast CDN delivery
- Automatic subsetting
- Browser caching
- Fallback fonts shown immediately

### FOUT Prevention

```css
font-display: swap;
```

Shows fallback fonts immediately, swaps when custom fonts load.

### Fallback Stack

```css
--font-body: "DM Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
--font-display: "DM Serif Display", Georgia, serif;
--font-heading: "Manrope", -apple-system, sans-serif;
--font-mono: "IBM Plex Mono", "SF Mono", Monaco, Consolas, monospace;
```

---

## Testing Checklist

When implementing typography:

- [ ] Correct font family assigned
- [ ] Appropriate size for context
- [ ] Proper line height
- [ ] Readable letter-spacing
- [ ] Sufficient contrast
- [ ] Readable line length
- [ ] Responsive on mobile
- [ ] Accessible to screen readers

---

## Quick Reference

**Headlines**: DM Serif Display, large sizes, tight leading  
**Body**: DM Sans, 15px, 1.65 line height  
**Headings**: Manrope, semibold, clear hierarchy  
**Technical**: IBM Plex Mono, sparingly, for precision  
**Eyebrows**: DM Sans, 10px uppercase, wide tracking  

---

**Last Updated**: December 2024  
**Status**: ✅ Complete & Operational
