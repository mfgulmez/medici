import { describe, it, expect } from 'vitest';
import { tokenizedSelectStyles } from '../Select';

describe('tokenizedSelectStyles', () => {
  const baseStyle: any = { color: 'black', background: 'none' };

  it('generates control styles based on focus state', () => {
    const focused = (tokenizedSelectStyles.control as any)(baseStyle, { isFocused: true });
    expect(focused.borderColor).toBe('var(--color-border-focus)');
    expect(focused.boxShadow).toBe('0 0 0 2px var(--color-primary-muted)');

    const unfocused = (tokenizedSelectStyles.control as any)(baseStyle, { isFocused: false });
    expect(unfocused.borderColor).toBe('var(--color-border-card)');
    expect(unfocused.boxShadow).toBe('none');
  });

  it('generates option styles based on selected and focused state', () => {
    const selected = (tokenizedSelectStyles.option as any)(baseStyle, {
      isSelected: true,
      isFocused: false,
    });
    expect(selected.backgroundColor).toBe('var(--color-primary)');
    expect(selected.color).toBe('#ffffff');

    const focused = (tokenizedSelectStyles.option as any)(baseStyle, {
      isSelected: false,
      isFocused: true,
    });
    expect(focused.backgroundColor).toBe('var(--color-surface-subtle-hover)');
    expect(focused.color).toBe('var(--color-text-main)');

    const idle = (tokenizedSelectStyles.option as any)(baseStyle, {
      isSelected: false,
      isFocused: false,
    });
    expect(idle.backgroundColor).toBe('transparent');
  });

  it('generates menu and menuList styles with elevated tokens', () => {
    const menu = (tokenizedSelectStyles.menu as any)(baseStyle, {} as any);
    expect(menu.backgroundColor).toBe('var(--color-surface-elevated)');

    const menuList = (tokenizedSelectStyles.menuList as any)(baseStyle, {} as any);
    expect(menuList.padding).toBe('4px');
  });

  it('generates multiValue and singleValue styles', () => {
    const mv = (tokenizedSelectStyles.multiValue as any)(baseStyle, {} as any);
    expect(mv.backgroundColor).toBe('var(--color-primary-muted)');

    const mvl = (tokenizedSelectStyles.multiValueLabel as any)(baseStyle, {} as any);
    expect(mvl.fontWeight).toBe(600);

    const mvr = (tokenizedSelectStyles.multiValueRemove as any)(baseStyle, {} as any);
    expect(mvr.color).toBe('var(--color-text-muted)');

    const input = (tokenizedSelectStyles.input as any)(baseStyle, {} as any);
    expect(input.color).toBe('var(--color-text-main)');

    const placeholder = (tokenizedSelectStyles.placeholder as any)(baseStyle, {} as any);
    expect(placeholder.color).toBe('var(--color-text-muted)');

    const sv = (tokenizedSelectStyles.singleValue as any)(baseStyle, {} as any);
    expect(sv.color).toBe('var(--color-text-main)');
  });
});
