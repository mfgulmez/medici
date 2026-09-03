import React from 'react';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, it, expect, vi } from 'vitest';
import { Tabs, TabsContent } from '../Tabs';

describe('Tabs Primitive', () => {
  const mockTabs = [
    { id: 'tab1', label: 'Birinci Sekme', count: 5 },
    { id: 'tab2', label: 'İkinci Sekme' },
    { id: 'tab3', label: 'Üçüncü Sekme' },
  ];

  it('renders tab list with labels and counts', () => {
    render(
      <Tabs value="tab1" onValueChange={() => {}} tabs={mockTabs}>
        <TabsContent value="tab1">İçerik 1</TabsContent>
        <TabsContent value="tab2">İçerik 2</TabsContent>
      </Tabs>
    );

    expect(screen.getByRole('tab', { name: /Birinci Sekme/ })).toBeInTheDocument();
    expect(screen.getByText('5')).toBeInTheDocument();
    expect(screen.getByRole('tab', { name: /İkinci Sekme/ })).toBeInTheDocument();
    expect(screen.getByText('İçerik 1')).toBeInTheDocument();
  });

  it('triggers onValueChange on tab click', async () => {
    const handleChange = vi.fn();
    render(
      <Tabs value="tab1" onValueChange={handleChange} tabs={mockTabs} />
    );

    const secondTab = screen.getByRole('tab', { name: /İkinci Sekme/ });
    await userEvent.click(secondTab);
    expect(handleChange).toHaveBeenCalledWith('tab2');
  });
});
