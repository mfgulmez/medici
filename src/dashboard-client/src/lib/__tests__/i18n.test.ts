import { describe, it, expect, beforeEach } from 'vitest';
import i18n from '../i18n';

import trCommon from '../../locales/tr/common.json';
import enCommon from '../../locales/en/common.json';
import trPortfolio from '../../locales/tr/portfolio.json';
import enPortfolio from '../../locales/en/portfolio.json';
import trBacktest from '../../locales/tr/backtest.json';
import enBacktest from '../../locales/en/backtest.json';
import trStrategies from '../../locales/tr/strategies.json';
import enStrategies from '../../locales/en/strategies.json';
import trModals from '../../locales/tr/modals.json';
import enModals from '../../locales/en/modals.json';

function getDeepKeys(obj: Record<string, any>, prefix = ''): string[] {
  return Object.keys(obj).reduce((res: string[], el: string) => {
    const name = prefix ? prefix + '.' + el : el;
    if (typeof obj[el] === 'object' && obj[el] !== null && !Array.isArray(obj[el])) {
      res.push(...getDeepKeys(obj[el], name));
    } else {
      res.push(name);
    }
    return res;
  }, []);
}

describe('i18n Internationalization Engine', () => {
  beforeEach(async () => {
    await i18n.changeLanguage('tr');
  });

  it('initializes with Turkish as default language', () => {
    expect(i18n.language).toMatch(/tr/i);
    expect(i18n.t('nav.portfolio', { ns: 'common' })).toBe('Portföy');
    expect(i18n.t('overview.netAssetValue', { ns: 'portfolio' })).toBe('Net Portföy Değeri');
  });

  it('switches languages cleanly to English and resolves translations', async () => {
    await i18n.changeLanguage('en');
    expect(i18n.language).toBe('en');
    expect(i18n.t('nav.portfolio', { ns: 'common' })).toBe('Portfolio');
    expect(i18n.t('overview.netAssetValue', { ns: 'portfolio' })).toBe('Net Asset Value');
    expect(i18n.t('form.runBacktest', { ns: 'backtest' })).toBe('Run Backtest');
    expect(i18n.t('killSwitch.title', { ns: 'strategies' })).toBe('Emergency Kill-Switch');
    expect(i18n.t('balance.title', { ns: 'modals' })).toBe('Cash Balance Transaction');
  });

  it('resolves bilingual financial glossing for Valör and Stopaj in TR and EN', async () => {
    // Turkish
    await i18n.changeLanguage('tr');
    expect(i18n.t('valor', { ns: 'portfolio', count: 2 })).toBe('Valör (T+2)');
    expect(i18n.t('stopaj', { ns: 'portfolio', rate: 10 })).toBe('Stopaj (%10)');

    // English with Turkish domain retention
    await i18n.changeLanguage('en');
    expect(i18n.t('valor', { ns: 'portfolio', count: 2 })).toBe('Value Date (Valör T+2)');
    expect(i18n.t('stopaj', { ns: 'portfolio', rate: 10 })).toBe('Withholding Tax (Stopaj %10)');
  });

  it('enforces 100% dictionary key parity between TR and EN common namespace', () => {
    const trKeys = getDeepKeys(trCommon).sort();
    const enKeys = getDeepKeys(enCommon).sort();
    expect(trKeys).toEqual(enKeys);
  });

  it('enforces 100% dictionary key parity between TR and EN portfolio namespace', () => {
    const trKeys = getDeepKeys(trPortfolio).sort();
    const enKeys = getDeepKeys(enPortfolio).sort();
    expect(trKeys).toEqual(enKeys);
  });

  it('enforces 100% dictionary key parity between TR and EN backtest namespace', () => {
    const trKeys = getDeepKeys(trBacktest).sort();
    const enKeys = getDeepKeys(enBacktest).sort();
    expect(trKeys).toEqual(enKeys);
  });

  it('enforces 100% dictionary key parity between TR and EN strategies namespace', () => {
    const trKeys = getDeepKeys(trStrategies).sort();
    const enKeys = getDeepKeys(enStrategies).sort();
    expect(trKeys).toEqual(enKeys);
  });

  it('enforces 100% dictionary key parity between TR and EN modals namespace', () => {
    const trKeys = getDeepKeys(trModals).sort();
    const enKeys = getDeepKeys(enModals).sort();
    expect(trKeys).toEqual(enKeys);
  });
});
