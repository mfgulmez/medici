import { describe, it, expect } from 'vitest';
import fs from 'node:fs';
import path from 'node:path';

describe('Self-Hosted Font Configuration (Ticket 51 / WP-01)', () => {
  const rootDir = path.resolve(__dirname, '../..');
  const packageJsonPath = path.join(rootDir, 'package.json');
  const mainTsxPath = path.join(rootDir, 'src/main.tsx');
  const indexHtmlPath = path.join(rootDir, 'index.html');
  const indexCssPath = path.join(rootDir, 'src/index.css');

  it('should declare @fontsource-variable packages in package.json dependencies', () => {
    const pkg = JSON.parse(fs.readFileSync(packageJsonPath, 'utf-8'));
    expect(pkg.dependencies).toBeDefined();
    expect(pkg.dependencies['@fontsource-variable/outfit']).toBeDefined();
    expect(pkg.dependencies['@fontsource-variable/inter']).toBeDefined();
    expect(pkg.dependencies['@fontsource-variable/jetbrains-mono']).toBeDefined();
  });

  it('should import variable font stylesheets in src/main.tsx', () => {
    const mainContent = fs.readFileSync(mainTsxPath, 'utf-8');
    expect(mainContent).toMatch(/import\s+['"]@fontsource-variable\/outfit['"]/);
    expect(mainContent).toMatch(/import\s+['"]@fontsource-variable\/inter['"]/);
    expect(mainContent).toMatch(/import\s+['"]@fontsource-variable\/jetbrains-mono['"]/);
  });

  it('should not contain Google Fonts CDN preconnect or stylesheet links in index.html', () => {
    const htmlContent = fs.readFileSync(indexHtmlPath, 'utf-8');
    expect(htmlContent).not.toContain('fonts.googleapis.com');
    expect(htmlContent).not.toContain('fonts.gstatic.com');
  });

  it('should define variable font family names in src/index.css', () => {
    const cssContent = fs.readFileSync(indexCssPath, 'utf-8');
    expect(cssContent).toMatch(/--font-heading:\s*['"]Outfit Variable['"]/);
    expect(cssContent).toMatch(/--font-main:\s*['"]Inter Variable['"]/);
    expect(cssContent).toMatch(/--font-mono:\s*['"]JetBrains Mono Variable['"]/);
  });
});
