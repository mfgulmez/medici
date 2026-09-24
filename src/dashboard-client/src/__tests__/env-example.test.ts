import { describe, it, expect } from 'vitest';
import fs from 'node:fs';
import path from 'node:path';

describe('Developer Environment Configuration Template (Ticket 56 / WP-06)', () => {
  const rootDir = path.resolve(__dirname, '../..');
  const envExamplePath = path.join(rootDir, '.env.example');
  const conventionsPath = path.join(rootDir, 'CONVENTIONS.md');
  const gitignorePath = path.join(rootDir, '.gitignore');

  it('should have .env.example present at the dashboard-client root', () => {
    expect(fs.existsSync(envExamplePath)).toBe(true);
  });

  it('should define all essential runtime Vite environment variables', () => {
    const envContent = fs.readFileSync(envExamplePath, 'utf-8');
    expect(envContent).toMatch(/^VITE_API_PROXY_TARGET=/m);
    expect(envContent).toMatch(/^VITE_SENTRY_DSN=/m);
    expect(envContent).toMatch(/^VITE_ENABLE_MOCK_API=/m);
    expect(envContent).toMatch(/^VITE_ENV=/m);
  });

  it('should document build-time Sentry variables used in vite.config.js', () => {
    const envContent = fs.readFileSync(envExamplePath, 'utf-8');
    expect(envContent).toContain('SENTRY_AUTH_TOKEN');
    expect(envContent).toContain('SENTRY_ORG');
    expect(envContent).toContain('SENTRY_PROJECT');
  });

  it('should not contain real secrets, API tokens, or private credentials', () => {
    const envContent = fs.readFileSync(envExamplePath, 'utf-8');
    // Ensure placeholder DSN is used
    expect(envContent).toContain('examplePublicKey');
    // Ensure SENTRY_AUTH_TOKEN is not populated with a real key
    const authTokenMatch = envContent.match(/SENTRY_AUTH_TOKEN=(\S+)/);
    if (authTokenMatch) {
      expect(authTokenMatch[1]).toBe('');
    }
  });

  it('should reference .env.example in CONVENTIONS.md developer onboarding guide', () => {
    const conventions = fs.readFileSync(conventionsPath, 'utf-8');
    expect(conventions).toContain('.env.example');
    expect(conventions).toContain('VITE_API_PROXY_TARGET');
    expect(conventions).toContain('VITE_SENTRY_DSN');
    expect(conventions).toContain('VITE_ENABLE_MOCK_API');
    expect(conventions).toContain('VITE_ENV');
  });

  it('should ensure .env is ignored and .env.example is tracked in .gitignore', () => {
    const gitignore = fs.readFileSync(gitignorePath, 'utf-8');
    expect(gitignore).toContain('.env');
    expect(gitignore).toContain('!.env.example');
  });
});
