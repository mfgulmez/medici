# 0029 - Mobile-First Regression Testing, Zero Overflow Invariance, and Touch Target Standards

**Status**: Accepted  
**Date**: 2026-09-04  

## Context
1. **Desktop-Biased CI Testing**: The automated Playwright test configuration (`playwright.config.ts`) tested exclusively against `Desktop Chrome`. Responsive mobile viewports (e.g. 390px width) were completely absent from automated regression suites.
2. **Undetected Viewport Overflow**: As a direct result of missing mobile assertions, severe layout defects (including horizontal navbar clipping and table truncation) persisted unnoticed in production code.

## Decision
We establish the following automated verification and quality assurance standards:

1. **Dual-Viewport Matrix in Playwright**:
   - `playwright.config.ts` must define both `Desktop Chrome` (1280x720/1440x900) and `Mobile Safari` (`devices['iPhone 14']` or `devices['Pixel 7']`) as mandatory CI test matrices.

2. **Zero Horizontal Overflow Invariance Assertion**:
   - Every page and modal test in `e2e/` must assert strict horizontal bounds:
     ```ts
     const hasOverflow = await page.evaluate(() => 
       document.documentElement.scrollWidth > document.documentElement.clientWidth
     );
     expect(hasOverflow).toBe(false);
     ```

3. **WCAG 2.5.5 Touch Target Compliance**:
   - Interactive mobile elements (tabs, quick trade triggers, modal closes) must enforce a minimum tappable surface area of **44×44px** (either directly or via padded hit slops).

## Consequences

### Positive
- **Guaranteed Mobile Integrity**: Viewport regressions, horizontal scroll leakage, and clipped actions are trapped automatically in local and CI validation passes.
- **Accessibility Certification**: Conforms to WCAG 2.5.5 Level AAA touch ergonomics and Apple Human Interface Guidelines.

### Negative / Trade-offs
- Increases local test execution time slightly due to running across dual viewport contexts.
