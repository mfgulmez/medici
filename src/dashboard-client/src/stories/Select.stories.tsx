import React, { useState } from 'react';
import type { Meta, StoryObj } from '@storybook/react';
import ReactSelect from 'react-select';
import { tokenizedSelectStyles } from '../components/ui/Select';

const meta: Meta = {
  title: 'UI/Select',
  tags: ['autodocs'],
};

export default meta;
type Story = StoryObj;

const options = [
  { value: 'THYAO', label: 'Türk Hava Yolları (THYAO)' },
  { value: 'GARAN', label: 'Garanti BBVA (GARAN)' },
  { value: 'AKBNK', label: 'Akbank (AKBNK)' },
  { value: 'KCHOL', label: 'Koç Holding (KCHOL)' },
  { value: 'ASELS', label: 'Aselsan (ASELS)' },
  { value: 'SISE', label: 'Şişecam (SISE)' },
];

function SingleSelectStory() {
  const [selected, setSelected] = useState<any>(options[0]);

  return (
    <div className="w-full max-w-sm space-y-2">
      <label className="text-2xs text-text-secondary font-bold tracking-wider uppercase">
        Hisse Senedi Seçimi
      </label>
      <ReactSelect
        options={options}
        value={selected}
        onChange={setSelected}
        styles={tokenizedSelectStyles}
        placeholder="Hisse ara..."
      />
      <div className="text-2xs text-text-muted mt-1 font-mono">Seçili Değer: {selected?.value}</div>
    </div>
  );
}

export const SingleSelect: Story = {
  render: () => <SingleSelectStory />,
};

function MultiSelectStory() {
  const [selected, setSelected] = useState<any>([options[0], options[1]]);

  return (
    <div className="w-full max-w-md space-y-2">
      <label className="text-2xs text-text-secondary font-bold tracking-wider uppercase">
        Portföy Çoklu Filtresi
      </label>
      <ReactSelect
        isMulti
        options={options}
        value={selected}
        onChange={setSelected}
        styles={tokenizedSelectStyles}
        placeholder="Hisseleri seçin..."
      />
    </div>
  );
}

export const MultiSelect: Story = {
  render: () => <MultiSelectStory />,
};

export const Disabled: Story = {
  render: () => (
    <div className="w-full max-w-sm space-y-2">
      <label className="text-2xs text-text-muted font-bold tracking-wider uppercase">
        Kilitli Seçim
      </label>
      <ReactSelect
        isDisabled
        options={options}
        defaultValue={options[0]}
        styles={tokenizedSelectStyles}
      />
    </div>
  ),
};
