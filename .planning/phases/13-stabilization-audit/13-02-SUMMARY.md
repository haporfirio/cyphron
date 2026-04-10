---
phase: 13-stabilization-audit
plan: 02
subsystem: frontend
tags: [cleanup, dead-code, landing-page, security-hygiene]
dependency_graph:
  requires: []
  provides: [clean-frontend, stable-landing-page]
  affects: [frontend-build]
tech_stack:
  added: [framer-motion]
  patterns: [toast-error-instead-of-console]
key_files:
  created:
    - frontend/src/components/landing/BeforeAfter.tsx
    - frontend/src/components/landing/GradientMesh.tsx
    - frontend/src/components/landing/ProblemStats.tsx
    - frontend/src/components/landing/ProductPreview.tsx
    - frontend/src/components/landing/Testimonials.tsx
  modified:
    - frontend/src/pages/ReportsPage.tsx
    - frontend/src/components/features/reports/ReportEditor.tsx
    - frontend/src/components/landing/AnimatedLandingLayout.tsx
    - frontend/src/components/landing/CTAFinal.tsx
    - frontend/src/components/landing/FAQAccordion.tsx
    - frontend/src/components/landing/Features3Pillars.tsx
    - frontend/src/components/landing/Footer.tsx
    - frontend/src/components/landing/Hero.tsx
    - frontend/src/components/landing/HowItWorksSteps.tsx
    - frontend/src/components/landing/Navbar.tsx
    - frontend/src/pages/LandingPage.tsx
    - frontend/src/App.tsx
    - frontend/package.json
  deleted:
    - frontend/src/components/landing/ParticleBackground.tsx
    - frontend/src/components/landing/PulseRings.tsx
    - frontend/src/components/landing/ScrollGradient.tsx
decisions:
  - "AppShell.tsx and layout/Navbar.tsx NOT deleted -- actively used by App.tsx router (plan incorrectly identified as dead code)"
  - "Landing page route added at /landing path to avoid conflicting with existing dashboard index route"
  - "logo-icon.svg import replaced with icon-512.svg in landing Navbar and Footer (missing asset)"
  - "console.error replaced with toast.error (user-facing feedback instead of silent log)"
metrics:
  duration: 11min
  completed: "2026-04-10T01:39:02Z"
  tasks: 2
  files: 20
---

# Phase 13 Plan 02: Frontend Dead Code Cleanup & Landing Page Stabilization Summary

**One-liner:** Removed 3 dead landing components, replaced 2 debug console.error with toast.error, and stabilized landing page with 13 components that build successfully.

## Tasks Completed

### Task 1: Remove dead code and debug console.error from frontend
**Commit:** `00deb9b`

- Deleted 3 dead landing page components: ParticleBackground.tsx, PulseRings.tsx, ScrollGradient.tsx
- Replaced `console.error("Erro ao baixar PDF")` with `toast.error("Erro ao baixar PDF.")` in ReportsPage.tsx and ReportEditor.tsx
- Verified zero console.log/warn/error remaining in frontend
- Verified zero references to deleted components

### Task 2: Stabilize landing page and verify frontend build
**Commit:** `92456d3`

- Restored and updated 8 existing landing page components (AnimatedLandingLayout, CTAFinal, FAQAccordion, Features3Pillars, Footer, Hero, HowItWorksSteps, Navbar)
- Added 5 new landing page components (BeforeAfter, GradientMesh, ProblemStats, ProductPreview, Testimonials)
- Fixed broken `logo-icon.svg` import in landing/Navbar.tsx and Footer.tsx (replaced with `icon-512.svg`)
- Added `/landing` route to App.tsx
- Installed framer-motion dependency for landing page animations
- Frontend build passes (`npm run build` exit 0)
- No lint errors in landing page files (13 pre-existing lint errors in other files, out of scope)

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] AppShell.tsx and layout/Navbar.tsx NOT deleted**
- **Found during:** Task 1 Step 1
- **Issue:** Plan identified AppShell.tsx and layout/Navbar.tsx as dead code, but AppShell is actively imported and used in App.tsx as the layout wrapper for all protected routes (`<Route element={<AppShell />}>`). AdminLayout/DashboardLayout do not exist in this codebase version.
- **Fix:** Skipped deletion of both files to prevent breaking the entire application routing.
- **Files preserved:** frontend/src/components/layout/AppShell.tsx, frontend/src/components/layout/Navbar.tsx

**2. [Rule 3 - Blocking] Fixed broken logo-icon.svg import**
- **Found during:** Task 2 Step 1
- **Issue:** landing/Navbar.tsx and Footer.tsx import `@/assets/cyphron_logo/logo-icon.svg` which does not exist in the codebase (was deleted in a prior phase).
- **Fix:** Replaced import with `@/assets/cyphron_logo/icon-512.svg` which exists.
- **Files modified:** frontend/src/components/landing/Navbar.tsx, frontend/src/components/landing/Footer.tsx

**3. [Rule 3 - Blocking] Installed missing framer-motion dependency**
- **Found during:** Task 2 Step 1
- **Issue:** Landing page components use framer-motion for animations, but the dependency was not in this worktree's package.json.
- **Fix:** Installed framer-motion via npm install.
- **Files modified:** frontend/package.json, frontend/package-lock.json

**4. [Rule 2 - Missing functionality] supabase.ts not present**
- **Found during:** Task 1 Step 3
- **Issue:** Plan mentions removing console.warn from `frontend/src/lib/supabase.ts`, but this file does not exist in the current codebase version (was added in a later phase that was reverted).
- **Fix:** No action needed -- file doesn't exist, so no console.warn to remove.

## Verification Results

| Check | Result |
|-------|--------|
| ParticleBackground.tsx deleted | PASS |
| PulseRings.tsx deleted | PASS |
| ScrollGradient.tsx deleted | PASS |
| Zero console.log/warn/error in frontend | PASS (0 matches) |
| Zero references to deleted components | PASS (0 matches) |
| All 12 landing components in LandingPage.tsx exist | PASS (13 files in landing/) |
| npm run build exits 0 | PASS |
| No lint errors in landing files | PASS |

## Threat Surface

T-13-05 (Information Disclosure via console.log): Mitigated -- both console.error instances replaced with user-facing toast.error.
T-13-06 (Dead code): Mitigated -- 3 dead components deleted.

## Self-Check: PASSED

- SUMMARY.md exists at correct path
- Commits 00deb9b and 92456d3 verified in git log
- Hero.tsx exists (landing component)
- LandingPage.tsx exists (page)
- ParticleBackground.tsx confirmed deleted
