import { describe, it, expect } from 'vitest';
import tailwindConfig from '../tailwind.config.js';
import packageJson from '../package.json';

interface PackageJsonShape {
  dependencies?: Record<string, string>;
}

describe('Mobile Design Token Invariance & Monorepo Setup', () => {
  const pkg = packageJson as PackageJsonShape;
  const colors = tailwindConfig.theme?.extend?.colors as Record<string, any>;

  it('should have required Expo SDK 53 dependencies in package.json', () => {
    expect(pkg.dependencies).toBeDefined();
    expect(pkg.dependencies?.['expo']).toMatch(/~53\./);
    expect(pkg.dependencies?.['react-native']).toBe('0.76.7');
    expect(pkg.dependencies?.['nativewind']).toBeDefined();
    expect(pkg.dependencies?.['expo-secure-store']).toBeDefined();
    expect(pkg.dependencies?.['expo-local-authentication']).toBeDefined();
    expect(pkg.dependencies?.['@medici/shared']).toBe('workspace:*');
  });

  it('should mirror dark-first core background tokens from src/index.css', () => {
    expect(colors).toBeDefined();
    expect(colors['bg-app']).toBe('#0a0e17');
    expect(colors['bg-subtle']).toBe('#0d131f');
  });

  it('should mirror surface card and elevated tokens', () => {
    expect(colors['surface-card']).toBe('rgba(17, 24, 39, 0.4)');
    expect(colors['surface-elevated']).toBe('#111827');
    expect(colors['surface-overlay']).toBe('rgba(0, 0, 0, 0.7)');
  });

  it('should mirror primary brand and accent tokens', () => {
    expect(colors.primary.DEFAULT).toBe('#2563eb');
    expect(colors.primary.hover).toBe('#1d4ed8');
    expect(colors['accent-blue'].DEFAULT).toBe('#2563eb');
    expect(colors['accent-purple'].DEFAULT).toBe('#9333ea');
    expect(colors['accent-neon'].DEFAULT).toBe('#2dd4bf');
    expect(colors['accent-gold'].DEFAULT).toBe('#f59e0b');
    expect(colors['accent-indigo'].DEFAULT).toBe('#6366f1');
  });

  it('should mirror semantic status feedback tokens', () => {
    expect(colors.success.DEFAULT).toBe('#10b981');
    expect(colors.danger.DEFAULT).toBe('#ef4444');
    expect(colors.warning.DEFAULT).toBe('#f59e0b');
    expect(colors.info.DEFAULT).toBe('#3b82f6');
  });

  it('should mirror typography and border tokens', () => {
    expect(colors['text-main']).toBe('#f8fafc');
    expect(colors['text-secondary']).toBe('#cbd5e1');
    expect(colors['text-muted']).toBe('#8896ab');
    expect(colors['border-card']).toBe('rgba(255, 255, 255, 0.08)');
  });

  it('should configure NativeWind preset', () => {
    expect(tailwindConfig.presets).toBeDefined();
    expect(tailwindConfig.presets?.length).toBeGreaterThan(0);
  });
});
