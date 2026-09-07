import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, beforeEach } from 'vitest';
import i18n from '../../../lib/i18n';
import { LanguageToggle } from '../LanguageToggle';

describe('LanguageToggle Component', () => {
  beforeEach(async () => {
    await i18n.changeLanguage('tr');
  });

  it('renders language toggle button with accessible aria-label', () => {
    render(<LanguageToggle />);
    const button = screen.getByTestId('language-toggle');
    expect(button).toBeInTheDocument();
    expect(button).toHaveAttribute('aria-label');
    expect(screen.getByText('TR')).toBeInTheDocument();
    expect(screen.getByText('EN')).toBeInTheDocument();
  });

  it('toggles language between TR and EN on click', async () => {
    render(<LanguageToggle />);
    const button = screen.getByTestId('language-toggle');

    expect(i18n.language).toMatch(/tr/i);

    fireEvent.click(button);
    expect(i18n.language).toBe('en');

    fireEvent.click(button);
    expect(i18n.language).toBe('tr');
  });
});
