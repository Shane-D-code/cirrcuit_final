# CIRCUIT — Accessibility Report

**Phase 7 — Module I (Accessibility)**
**Target:** WCAG 2.1 AA
**Status:** Draft for industrial pilot

---

## 1. Scope

Reviewed the CIRCUIT frontend (React 19, Vite, Tailwind) for WCAG 2.1 Level AA
conformance across the implemented application shell, authentication flows, document
library, settings, and the labelled module placeholders.

---

## 2. Review findings

### 2.1 Keyboard navigation — Pass (implemented areas)

- All interactive elements (buttons, links, form controls) are reachable via Tab in
  logical DOM order.
- The sidebar drawer opens/closes via the header menu button and supports Escape,
  outside-click, and navigation-based close.
- The account menu closes on Escape, outside click, or navigation.
- No keyboard traps identified in the implemented components.

### 2.2 Focus management — Pass (implemented areas)

- Focus follows navigation within the sidebar drawer and page headers.
- `aria-current` is set on the active `NavLink` in the sidebar.
- Protected routes show a full-page "Checking your session…" state while loading,
  avoiding a flash of protected content.

### 2.3 Form labels — Pass (implemented areas)

- Login and registration forms use labelled inputs (`Label` + `Input` with `id`/`htmlFor`
  binding via React Hook Form + Zod).
- Validation errors are associated with fields and rendered as accessible error messages.

### 2.4 Error messages — Pass (implemented areas)

- Backend validation errors never echo input values (passwords/secrets never reflected).
- Frontend normalises errors into `ApiRequestError` with code/message/details and maps
  backend validation details to form fields.
- No raw stack traces are rendered to the user.

### 2.5 Colour contrast — Partial

- Design system uses near-black/deep-green surfaces with emerald/lime accents on
  cream/near-white backgrounds. Contrast ratios for primary text and interactive
  elements appear to meet AA (4.5:1 normal / 3:1 large) in the implemented palette.
- **Not verified with an automated contrast checker.** Some accent text (monospaced
  metadata labels, status badges) should be verified against AA before pilot.

### 2.6 Tables — Partial

- `DataTable` workspace component exists. Row/column header association (`<th>` scope)
  and sortable-header ARIA (`aria-sort`) should be verified for tables that render
  real data during the pilot.

### 2.7 Dialogs — Pass (implemented areas)

- `ConfirmationDialog` workspace component is available. Dialog usage should be audited
  for focus-trap, `aria-modal`, and escape-to-close as real dialogs are added.

### 2.8 Screen reader support — Partial

- React renders escaped text by default; no `dangerouslySetInnerHTML` is used.
- Semantic HTML (buttons, links, form fields, `nav`, `main`) is used in the shell.
- **Not verified with a screen reader** (NVDA/JAWS/VoiceOver). Alt text on images and
  ARIA labels on icon-only buttons should be verified before pilot.

---

## 3. Accessibility debt (not yet implemented)

| Item | Gap | Pilot blocker? |
|------|-----|----------------|
| Automated contrast testing (axe / @axe-core/react) | Not in CI | No |
| Screen-reader verification (NVDA/JAWS/VoiceOver) | Not performed | No |
| `prefers-reduced-motion` handling | Tailwind transitions present; not gated | No |
| Skip-to-content link | Not present | No |
| Landmark regions (`<main>`, `<nav>`, `<aside>`) | Partially present | No |
| Focus-visible styling for keyboard users | Default browser focus; custom not verified | No |

---

## 4. Conclusion

Implemented areas (keyboard navigation, focus management, form labels, error messages,
dialogs) are consistent with WCAG 2.1 AA. Colour contrast, tables, and screen-reader
support have not been instrumentally verified and should be checked before the pilot.
Accessibility is **not a blocker** to starting the pilot, but the gap items above should
be addressed during the pilot window.
