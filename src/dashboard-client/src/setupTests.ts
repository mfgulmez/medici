import '@testing-library/jest-dom';
import { toHaveNoViolations } from 'jest-axe';
import { expect } from 'vitest';
import i18n from './lib/i18n';

i18n.changeLanguage('tr');

expect.extend(toHaveNoViolations);

class MockResizeObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
}

globalThis.ResizeObserver = MockResizeObserver as any;
if (typeof window !== 'undefined') {
  window.ResizeObserver = MockResizeObserver as any;
}
