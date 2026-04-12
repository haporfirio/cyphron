---
phase: 15-ui-polish-mvp-validation
plan: 01
subsystem: frontend-landing
status: completed
tags: [landing-page, whatsapp-removal, performance, framer-motion]
dependency_graph:
  requires: []
  provides: [whatsapp-free-landing, optimized-animations]
  affects:
    - frontend/src/components/landing/Hero.tsx
    - frontend/src/components/landing/CTAFinal.tsx
    - frontend/src/components/landing/Navbar.tsx
    - frontend/src/components/landing/Footer.tsx
    - frontend/src/components/landing/ProblemStats.tsx
    - frontend/src/components/landing/BeforeAfter.tsx
    - frontend/src/components/landing/Features3Pillars.tsx
    - frontend/src/components/landing/HowItWorksSteps.tsx
    - frontend/src/components/landing/Testimonials.tsx
    - frontend/src/components/landing/FAQAccordion.tsx
tech_stack:
  added: []
  patterns: [single-motion-wrapper, scroll-to-anchor]
key_files:
  created: []
  modified:
    - frontend/src/components/landing/Hero.tsx
    - frontend/src/components/landing/CTAFinal.tsx
    - frontend/src/components/landing/Navbar.tsx
    - frontend/src/components/landing/Footer.tsx
    - frontend/src/components/landing/ProblemStats.tsx
    - frontend/src/components/landing/BeforeAfter.tsx
    - frontend/src/components/landing/Features3Pillars.tsx
    - frontend/src/components/landing/HowItWorksSteps.tsx
    - frontend/src/components/landing/Testimonials.tsx
    - frontend/src/components/landing/FAQAccordion.tsx
decisions:
  - "All WhatsApp references removed across Hero, CTAFinal, Navbar, Footer"
  - "CTAs now scroll to #contato section via smooth scrollIntoView"
  - "CTAFinal form submit shows confirmation without external redirect"
  - "Footer WhatsApp link replaced with mailto:contato@cyphron.com.br"
  - "Each section reduced to single motion.div wrapper (max 0.3s, y:16)"
  - "Removed staggered child animations from all landing components"
metrics:
  duration: 15min
  completed_date: "2026-04-12"
  tasks_completed: 2
  tasks_total: 2
---

# Phase 15 Plan 01: WhatsApp Removal + Performance Optimization

## Completed Tasks

### Task 1: Remove all WhatsApp references and update CTAs to scroll to #contato

**Commit:** `e489068`

- Removed `WHATSAPP_URL` constant from Hero.tsx, CTAFinal.tsx, Navbar.tsx, Footer.tsx
- Hero CTA "Solicitar Demonstracao" changed from `<a href={WHATSAPP_URL}>` to `<button>` with `scrollIntoView({ behavior: 'smooth' })` to #contato
- Navbar desktop+mobile CTAs changed to scroll to #contato via `handleAnchorClick`
- CTAFinal: removed WhatsApp button, form submit shows confirmation message ("Entraremos em contato em breve pelo email informado")
- Footer: WhatsApp link replaced with `mailto:contato@cyphron.com.br` and #contato scroll link

**Verification:** `grep -rn "whatsapp\|WHATSAPP\|wa\.me" frontend/src/components/landing/` returns zero results.

### Task 2: Optimize framer-motion animations for perceived performance

**Commit:** `3d8c1d6`

- ProblemStats: replaced staggered motion.div per card with single motion.div wrapper
- BeforeAfter: replaced 3 motion.div elements with single wrapper
- Features3Pillars: replaced staggered motion.div per feature with single wrapper
- HowItWorksSteps: replaced staggered steps + timeline items with single wrapper
- Testimonials: replaced 2 motion.div elements with single wrapper
- FAQAccordion: replaced 2 motion.div elements with single wrapper

All sections now use: `{ opacity: 0, y: 16 }` initial, `duration: 0.3`, `viewport: { once: true, margin: "-80px" }`

**Verification:** No `duration: 0.5+` or `y: 24+` in landing components. TypeScript compiles cleanly.

## Deviations from Plan

None.

## Known Stubs

None.

## Threat Flags

None — landing page is public, no auth required, no user input processed server-side.

## Self-Check: PASSED

- FOUND: Zero WhatsApp references in landing components
- FOUND: All animation durations <= 0.3s
- FOUND: All y offsets <= 16px
- FOUND: TypeScript compiles without errors
