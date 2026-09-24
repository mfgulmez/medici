import { describe, it, expect } from 'vitest';
import fs from 'node:fs';
import path from 'node:path';
import trCommon from '../locales/tr/common.json';
import enCommon from '../locales/en/common.json';

describe('ARIA Labels Localization & Standardization (Ticket 52 / WP-02)', () => {
  it('should have parity between Turkish and English aria namespaces', () => {
    const trAriaKeys = Object.keys(trCommon.aria).sort();
    const enAriaKeys = Object.keys(enCommon.aria).sort();

    expect(trAriaKeys).toEqual(enAriaKeys);
  });

  it('should contain all required ARIA keys in both dictionaries', () => {
    const requiredKeys = [
      'brandHome',
      'mainNav',
      'logout',
      'rebalancingSignals',
      'marketOpportunities',
      'signalCard',
      'assetAllocation',
      'equityCurveChart',
      'drawdownChart',
      'timeframeGroup',
      'viewKapDisclosure',
      'viewDetails',
      'searchMarket',
      'marketList',
      'tradeHistoryList',
      'showPassword',
      'hidePassword',
      'showConfirmPassword',
      'hideConfirmPassword',
      'closeModal',
      'membershipPlan',
      'saveItem',
      'cancelItem',
      'renameOptimization',
      'deleteOptimization',
      'renameBacktest',
      'deleteBacktest',
      'killSwitchTrigger',
      'agentTrigger',
      'agentDrawer',
      'agentInput',
      'explainWidget',
      'quickActionFAB',
      'bottomTabs',
      'navigationTabs',
      'backtestModes',
    ];

    for (const key of requiredKeys) {
      expect(trCommon.aria).toHaveProperty(key);
      expect(enCommon.aria).toHaveProperty(key);
      expect((trCommon.aria as Record<string, string>)[key].trim().length).toBeGreaterThan(0);
      expect((enCommon.aria as Record<string, string>)[key].trim().length).toBeGreaterThan(0);
    }
  });

  it('should not have hardcoded static string literals in aria-label attributes in production components', () => {
    const rootDir = path.resolve(__dirname, '..');
    const targetDirs = [
      path.join(rootDir, 'components/dashboard'),
      path.join(rootDir, 'components/ui'),
      path.join(rootDir, 'components/agent'),
      path.join(rootDir, 'components/strategies'),
      path.join(rootDir, 'components/layout'),
      path.join(rootDir, 'pages'),
    ];

    const hardcodedAriaRegex = /aria-label="([^"]+)"|ariaLabel="([^"]+)"/g;
    const violations: { file: string; match: string }[] = [];

    function scanDir(dir: string) {
      if (!fs.existsSync(dir)) return;
      const entries = fs.readdirSync(dir, { withFileTypes: true });
      for (const entry of entries) {
        const fullPath = path.join(dir, entry.name);
        if (entry.isDirectory()) {
          if (entry.name !== '__tests__' && entry.name !== 'node_modules') {
            scanDir(fullPath);
          }
        } else if (entry.isFile() && (entry.name.endsWith('.tsx') || entry.name.endsWith('.ts'))) {
          if (entry.name.includes('.test.') || entry.name.includes('.stories.')) {
            continue;
          }
          const content = fs.readFileSync(fullPath, 'utf-8');
          let match: RegExpExecArray | null;
          while ((match = hardcodedAriaRegex.exec(content)) !== null) {
            violations.push({
              file: path.relative(rootDir, fullPath),
              match: match[0],
            });
          }
        }
      }
    }

    for (const dir of targetDirs) {
      scanDir(dir);
    }

    expect(violations).toEqual([]);
  });
});
