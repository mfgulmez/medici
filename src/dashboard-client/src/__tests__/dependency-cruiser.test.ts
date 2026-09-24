import { describe, it, expect } from 'vitest';
import fs from 'node:fs';
import path from 'node:path';

describe('Architectural Boundary Enforcement (Ticket 57 / WP-07)', () => {
  const rootDir = path.resolve(__dirname, '../..');
  const depCruiserConfigPath = path.join(rootDir, '.dependency-cruiser.cjs');
  const packageJsonPath = path.join(rootDir, 'package.json');
  const conventionsPath = path.join(rootDir, 'CONVENTIONS.md');

  it('should have .dependency-cruiser.cjs configuration file present', () => {
    expect(fs.existsSync(depCruiserConfigPath)).toBe(true);
  });

  it('should configure required architectural boundary rules in .dependency-cruiser.cjs', () => {
    const configContent = fs.readFileSync(depCruiserConfigPath, 'utf-8');
    expect(configContent).toContain('no-ui-importing-domains');
    expect(configContent).toContain('no-stores-importing-hooks');
    expect(configContent).toContain('no-hooks-importing-components');
    expect(configContent).toContain('no-circular-dependencies');
  });

  it('should declare dependency-cruiser in package.json devDependencies', () => {
    const pkg = JSON.parse(fs.readFileSync(packageJsonPath, 'utf-8'));
    expect(pkg.devDependencies['dependency-cruiser']).toBeDefined();
  });

  it('should define lint:deps script and integrate it into validate script', () => {
    const pkg = JSON.parse(fs.readFileSync(packageJsonPath, 'utf-8'));
    expect(pkg.scripts['lint:deps']).toBeDefined();
    expect(pkg.scripts['lint:deps']).toContain('depcruise');
    expect(pkg.scripts['lint:deps']).toContain('.dependency-cruiser.cjs');
    expect(pkg.scripts['validate']).toContain('npm run lint:deps');
  });

  it('should document dependency boundary rules in CONVENTIONS.md', () => {
    const conventions = fs.readFileSync(conventionsPath, 'utf-8');
    expect(conventions).toContain('dependency-cruiser');
    expect(conventions).toContain('lint:deps');
  });
});
