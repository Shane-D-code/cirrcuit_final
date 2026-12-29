# CIRCUIT — Frontend Design System Review

**Date:** 2026-12-28  
**Design system:** Editorial Industrial  
**Based on:** FRONTEND_UX_AUDIT.md

---

## 1. Design Identity

The **Editorial Industrial** design system creates an editorial, contemporary, magazine-inspired industrial intelligence platform. The interface feels expressive, polished, and memorable — editorial rather than conventional enterprise SaaS, visually warm and sophisticated, spacious with strong typographic hierarchy, modern without looking like a generic AI dashboard.

---

## 2. Colour System

| Token | Hex | Usage |
|-------|-----|-------|
| Warm ivory | `#F8F5ED` | Page background |
| Paper white | `#FFFDF8` | Card surfaces |
| Subtle grid lines | `#E5E1D7` | Borders, dividers |
| Deep charcoal | `#252525` | Primary text, headings |
| Muted text | `#696A64` | Secondary text, labels |
| Sage green | `#B8CE91` | Primary accent, success states |
| Soft pink | `#F2AFC4` | Secondary accent, highlights, warnings |
| Muted cyan | `#A9DDE0` | Tertiary accent, information |

Pastel colours are used for section backgrounds, highlights, tags, and visual groupings. Accessible contrast is maintained for all text and controls.

Semantic colours:
- Success: `#B8CE91` (sage)
- Warning: `#F2AFC4` (soft pink)
- Error: `#D9A5A5` (muted red)
- Neutral: `#696A64` (muted text)

---

## 3. Typography

| Use | Font | Notes |
|-----|------|-------|
| Display headings | Libre Baskerville (serif) | Expressive, editorial, uppercase optional |
| Section headings | Libre Baskerville (serif) | Expressive, editorial |
| Interface headings | Libre Baskerville (serif) | Consistent with display |
| Body text | Inter (sans-serif) | Clean, readable |
| Navigation | Inter (sans-serif) | Clean, compact |
| Forms | Inter (sans-serif) | Clean, compact |
| Tables | Inter (sans-serif) | Clean, data-dense |
| Buttons | Inter (sans-serif) | Clean, compact |
| Technical identifiers | IBM Plex Mono (monospace) | Material IDs, quantities, timestamps, metadata sparingly |

A consistent typography scale is used. Headings are not oversized on data pages.

---

## 4. Layout and Composition

| Token | Value |
|-------|-------|
| Sidebar width | 256px |
| Sidebar collapsed | 72px |
| Header height | 64px |
| Max content width | ~1440px |
| Content padding | 24px |
| Section gap | 48px |
| Border radius | 4px default, 6px md, 8px lg, 12px xl, 9999px pill |

Design elements:
- Subtle graph-paper backgrounds
- Large editorial hero sections
- Asymmetric two-column layouts
- Horizontal feature-card arrangements
- Generous whitespace
- Thin borders and restrained rounded corners
- Pastel section transitions
- Minimal pill-shaped buttons
- Small uppercase eyebrow labels
- Visually distinct content sections

Navigation uses a sidebar with compact sections and a top header bar. Mobile uses a bottom tab navigation.

---

## 5. Redesigned Components

### Core UI Components (`src/components/ui/`)

| Component | Design |
|-----------|--------|
| Button | Pill-shaped, primary (charcoal), secondary (paper), ghost (transparent), danger (soft error), outline (border) |
| Card | Rounded-lg, thin border, paper white surface, no shadow by default |
| Alert | Rounded-lg, pastel-tinted backgrounds with matching borders |
| Badge | Pill-shaped, small monospace text, pastel-tinted variants |
| Input | Rounded-lg, thin border, paper white surface, charcoal focus ring |
| Select | Rounded-lg, thin border, paper white surface, with label/hint/error support |
| Textarea | Rounded-lg, thin border, paper white surface, with label/hint/error support |

### Workspace Components (`src/components/workspace/`)

| Component | Design |
|-----------|--------|
| MetricCard | Editorial statistic panel with serif value display |
| DataTable | Clean paper-like table with thin borders |
| DetailDrawer | Right-slide drawer with paper white surface |
| EvidenceCard | Structured document panel |
| SecondaryTabs | Pill-based navigation with pastel active state |
| FilterBar | Compact filter bar with pastel accents |
| FilterPanel | Collapsible filter panel |
| EditorialHero | Large editorial hero with serif headline, pastel rule |
| ActivityTimeline | Vertical timeline with pastel status dots |
| ConfirmationDialog | Centered modal with pastel accents |
| UploadZone | Dashed border drop zone with pastel hover |
| PropertyCard | Structured property display card |
| StandardClauseCard | Compliance clause card |
| AssessmentResultCard | Assessment result with outcome indicators |
| Stepper | Numbered step workflow |
| EditorialHero | Magazine-style hero section |

---

## 6. Layout Components (`src/components/layout/`)

| Component | Design |
|-----------|--------|
| AppShell | Main shell with sidebar, header, main content, footer |
| Header | Top navigation with search, account menu |
| Sidebar | Compact sidebar with icon + label sections |
| PageHeader | Editorial page header with eyebrow, serif title, pastel rule |
| Breadcrumbs | Monospace breadcrumb navigation |
| PageContainer | Centered max-width container |
| MobileNavigation | Bottom tab bar for mobile |
| AuthLayout | Two-column auth layout with editorial hero |

---

## 7. Migration from Coastal Editorial Industrial

The previous **Coastal Editorial Industrial** design system (teal #1B4A5E, deep teal #12303D, moss #3F6B4F, paper #F0E7DA) has been replaced by **Editorial Industrial**. Legacy `coastal-*` and `circuit-*` Tailwind color classes are preserved as aliases mapped to the new editorial palette for backward compatibility.

---

## 8. Component Consistency

All components use a unified color system. No hardcoded hex colors remain in components. All colours reference the design token system through Tailwind classes.
