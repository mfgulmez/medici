import { describe, it, expect } from 'vitest';
import fs from 'node:fs';
import path from 'node:path';

describe('PWA & Offline Service Worker Configuration (Ticket 60 / WP-10 / REM-10)', () => {
  const rootDir = path.resolve(__dirname, '../..');
  const packageJsonPath = path.join(rootDir, 'package.json');
  const viteConfigPath = path.join(rootDir, 'vite.config.js');
  const indexHtmlPath = path.join(rootDir, 'index.html');
  const publicDir = path.join(rootDir, 'public');

  it('should declare vite-plugin-pwa in package.json devDependencies', () => {
    const pkg = JSON.parse(fs.readFileSync(packageJsonPath, 'utf-8'));
    expect(pkg.devDependencies).toBeDefined();
    expect(pkg.devDependencies['vite-plugin-pwa']).toBeDefined();
  });

  it('should import and configure VitePWA plugin in vite.config.js', () => {
    const viteConfig = fs.readFileSync(viteConfigPath, 'utf-8');
    expect(viteConfig).toMatch(/import\s*\{\s*VitePWA\s*\}\s*from\s*['"]vite-plugin-pwa['"]/);
    expect(viteConfig).toContain('VitePWA(');
    expect(viteConfig).toContain("registerType: 'autoUpdate'");
  });

  it('should specify standard PWA metadata and manifest in vite.config.js', () => {
    const viteConfig = fs.readFileSync(viteConfigPath, 'utf-8');
    expect(viteConfig).toContain("name: 'Medici — Institutional Investment Platform'");
    expect(viteConfig).toContain("short_name: 'Medici'");
    expect(viteConfig).toContain("theme_color: '#0A0E17'");
    expect(viteConfig).toContain("background_color: '#0A0E17'");
    expect(viteConfig).toContain("display: 'standalone'");
    expect(viteConfig).toContain("src: '/favicon.svg'");
  });

  it('should define Workbox glob patterns for offline asset caching in vite.config.js', () => {
    const viteConfig = fs.readFileSync(viteConfigPath, 'utf-8');
    expect(viteConfig).toContain('workbox:');
    expect(viteConfig).toContain('globPatterns:');
    expect(viteConfig).toMatch(/['"]\*\*\/\*\.\{js,css,html,ico,png,svg,woff2\}['"]/);
  });

  it('should have all static assets declared in includeAssets present in public/', () => {
    expect(fs.existsSync(path.join(publicDir, 'favicon.svg'))).toBe(true);
    expect(fs.existsSync(path.join(publicDir, 'hero.png'))).toBe(true);
    expect(fs.existsSync(path.join(publicDir, 'robots.txt'))).toBe(true);
  });

  it('should align theme-color meta tag in index.html with PWA manifest theme_color', () => {
    const html = fs.readFileSync(indexHtmlPath, 'utf-8');
    expect(html).toContain('name="theme-color" content="#0A0E17"');
  });

  it('should emit sw.js, registerSW.js, and manifest.webmanifest in dist directory after build', () => {
    const distDir = path.join(rootDir, 'dist');
    if (fs.existsSync(distDir)) {
      expect(fs.existsSync(path.join(distDir, 'sw.js'))).toBe(true);
      expect(fs.existsSync(path.join(distDir, 'registerSW.js'))).toBe(true);
      expect(fs.existsSync(path.join(distDir, 'manifest.webmanifest'))).toBe(true);

      const manifest = JSON.parse(
        fs.readFileSync(path.join(distDir, 'manifest.webmanifest'), 'utf-8')
      );
      expect(manifest.name).toBe('Medici — Institutional Investment Platform');
      expect(manifest.short_name).toBe('Medici');
      expect(manifest.theme_color).toBe('#0A0E17');
      expect(manifest.background_color).toBe('#0A0E17');
      expect(manifest.display).toBe('standalone');
      expect(manifest.icons).toEqual(
        expect.arrayContaining([
          expect.objectContaining({
            src: '/favicon.svg',
            type: 'image/svg+xml',
            purpose: 'any maskable',
          }),
        ])
      );
    }
  });
});
