import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';
import LanguageDetector from 'i18next-browser-languagedetector';

import trCommon from '../locales/tr/common.json';
import trPortfolio from '../locales/tr/portfolio.json';
import trBacktest from '../locales/tr/backtest.json';
import trStrategies from '../locales/tr/strategies.json';
import trModals from '../locales/tr/modals.json';

import enCommon from '../locales/en/common.json';
import enPortfolio from '../locales/en/portfolio.json';
import enBacktest from '../locales/en/backtest.json';
import enStrategies from '../locales/en/strategies.json';
import enModals from '../locales/en/modals.json';

export const defaultNS = 'common';
export const resources = {
  tr: {
    common: trCommon,
    portfolio: trPortfolio,
    backtest: trBacktest,
    strategies: trStrategies,
    modals: trModals,
  },
  en: {
    common: enCommon,
    portfolio: enPortfolio,
    backtest: enBacktest,
    strategies: enStrategies,
    modals: enModals,
  },
} as const;

i18n
  .use(LanguageDetector)
  .use(initReactI18next)
  .init({
    fallbackLng: 'tr',
    supportedLngs: ['tr', 'en'],
    defaultNS,
    resources,
    detection: {
      order: ['localStorage', 'navigator'],
      lookupLocalStorage: 'i18nextLng',
      caches: ['localStorage'],
    },
    interpolation: {
      escapeValue: false,
    },
    react: {
      useSuspense: false,
    },
  });

export default i18n;
