import React from 'react';
import * as RadixTabs from '@radix-ui/react-tabs';
import { useTranslation } from 'react-i18next';
import { cn } from '../../lib/utils';

export interface TabItem {
  id: string;
  label: string;
  count?: number;
  icon?: React.ReactNode;
}

export interface TabsProps {
  value: string;
  onValueChange: (value: string) => void;
  tabs: TabItem[];
  children?: React.ReactNode;
  className?: string;
  ariaLabel?: string;
}

export function Tabs({
  value,
  onValueChange,
  tabs,
  children,
  className = '',
  ariaLabel,
}: TabsProps) {
  const { t } = useTranslation();
  const effectiveAriaLabel = ariaLabel || t('common:aria.navigationTabs', 'Sekmeler');

  return (
    <RadixTabs.Root
      value={value}
      onValueChange={onValueChange}
      className={cn('flex w-full flex-col', className)}
    >
      <RadixTabs.List
        aria-label={effectiveAriaLabel}
        className="border-border-subtle flex scrollbar-none gap-2 overflow-x-auto border-b"
      >
        {tabs.map((tab) => (
          <RadixTabs.Trigger
            key={tab.id}
            value={tab.id}
            onClick={() => onValueChange(tab.id)}
            className={cn(
              'group relative flex cursor-pointer items-center gap-2 px-3 py-2 text-xs font-bold tracking-wider uppercase transition-all duration-200',
              'text-text-secondary hover:text-text-main focus-visible:ring-primary rounded-t-md focus-visible:ring-2 focus-visible:outline-none',
              'data-[state=active]:text-primary data-[state=active]:border-primary data-[state=active]:bg-primary-subtle data-[state=active]:border-b-2'
            )}
          >
            {tab.icon && <span className="shrink-0">{tab.icon}</span>}
            <span>{tab.label}</span>
            {tab.count !== undefined && (
              <span
                className={cn(
                  'py-0.2 text-2xs rounded-full px-1.5 font-mono font-medium transition-colors',
                  'bg-surface-subtle-hover text-text-muted group-data-[state=active]:bg-primary-muted group-data-[state=active]:text-primary'
                )}
              >
                {tab.count}
              </span>
            )}
          </RadixTabs.Trigger>
        ))}
      </RadixTabs.List>
      {children}
    </RadixTabs.Root>
  );
}

export const TabsContent = RadixTabs.Content;
