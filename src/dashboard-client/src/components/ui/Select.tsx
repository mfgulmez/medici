import React from 'react';
import type { StylesConfig } from 'react-select';

export const tokenizedSelectStyles: StylesConfig<any, boolean> = {
  control: (base, state) => ({
    ...base,
    backgroundColor: 'var(--color-surface-input)',
    borderColor: state.isFocused
      ? 'var(--color-border-focus)'
      : 'var(--color-border-card)',
    boxShadow: state.isFocused ? '0 0 0 2px var(--color-primary-muted)' : 'none',
    borderRadius: 'var(--radius-md)',
    minHeight: '38px',
    fontSize: 'var(--text-xs)',
    color: 'var(--color-text-main)',
    '&:hover': {
      borderColor: 'var(--color-border-card-hover)',
    },
  }),
  menu: (base) => ({
    ...base,
    backgroundColor: 'var(--color-surface-elevated)',
    border: '1px solid var(--color-border-card)',
    borderRadius: 'var(--radius-lg)',
    boxShadow: 'var(--shadow-modal)',
    zIndex: Number('var(--z-dropdown)') || 50,
    overflow: 'hidden',
  }),
  menuList: (base) => ({
    ...base,
    padding: '4px',
  }),
  option: (base, state) => ({
    ...base,
    backgroundColor: state.isSelected
      ? 'var(--color-primary)'
      : state.isFocused
        ? 'var(--color-surface-subtle-hover)'
        : 'transparent',
    color: state.isSelected
      ? '#ffffff'
      : 'var(--color-text-main)',
    fontSize: 'var(--text-xs)',
    borderRadius: 'var(--radius-sm)',
    padding: '6px 10px',
    cursor: 'pointer',
    '&:active': {
      backgroundColor: 'var(--color-primary-active)',
    },
  }),
  multiValue: (base) => ({
    ...base,
    backgroundColor: 'var(--color-primary-muted)',
    border: '1px solid rgba(37, 99, 235, 0.3)',
    borderRadius: 'var(--radius-sm)',
  }),
  multiValueLabel: (base) => ({
    ...base,
    color: 'var(--color-text-main)',
    fontSize: 'var(--text-xs)',
    fontWeight: 600,
  }),
  multiValueRemove: (base) => ({
    ...base,
    color: 'var(--color-text-muted)',
    borderRadius: 'var(--radius-sm)',
    '&:hover': {
      backgroundColor: 'var(--color-danger-muted)',
      color: 'var(--color-danger)',
    },
  }),
  input: (base) => ({
    ...base,
    color: 'var(--color-text-main)',
    fontSize: 'var(--text-xs)',
  }),
  placeholder: (base) => ({
    ...base,
    color: 'var(--color-text-muted)',
    fontSize: 'var(--text-xs)',
  }),
  singleValue: (base) => ({
    ...base,
    color: 'var(--color-text-main)',
    fontSize: 'var(--text-xs)',
  }),
};
