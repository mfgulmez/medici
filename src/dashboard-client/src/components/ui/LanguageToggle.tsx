import React from 'react';
import { useTranslation } from 'react-i18next';
import { Globe } from 'lucide-react';

export interface LanguageToggleProps {
  className?: string;
}

export const LanguageToggle: React.FC<LanguageToggleProps> = ({ className = '' }) => {
  const { i18n, t } = useTranslation('common');
  const currentLang = (i18n.language || 'tr').toLowerCase().startsWith('en') ? 'en' : 'tr';

  const toggleLanguage = () => {
    const nextLang = currentLang === 'tr' ? 'en' : 'tr';
    i18n.changeLanguage(nextLang);
  };

  return (
    <button
      type="button"
      onClick={toggleLanguage}
      data-testid="language-toggle"
      aria-label={t('aria.languageToggle', 'Dil Değiştirici (TR/EN)')}
      className={`inline-flex items-center gap-1.5 rounded-lg border border-neutral-700/60 bg-neutral-800/80 px-2.5 py-1 text-xs font-semibold text-neutral-200 transition-all duration-200 hover:bg-neutral-700/80 focus:ring-2 focus:ring-emerald-500/50 focus:outline-none ${className}`}
    >
      <Globe className="h-3.5 w-3.5 shrink-0 text-emerald-400" />
      <span className="tracking-wider">
        <span className={currentLang === 'tr' ? 'font-bold text-emerald-400' : 'text-neutral-400'}>
          TR
        </span>
        <span className="mx-0.5 text-neutral-600">/</span>
        <span className={currentLang === 'en' ? 'font-bold text-emerald-400' : 'text-neutral-400'}>
          EN
        </span>
      </span>
    </button>
  );
};

export default LanguageToggle;
