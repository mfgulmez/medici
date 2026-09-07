import React, { useState } from 'react';
import type { Meta, StoryObj } from '@storybook/react';
import { Tabs, TabsContent } from '../components/ui/Tabs';
import { PieChart, TrendingUp, History, Shield } from 'lucide-react';

const meta: Meta<typeof Tabs> = {
  title: 'UI/Tabs',
  component: Tabs,
  tags: ['autodocs'],
};

export default meta;
type Story = StoryObj<typeof Tabs>;

function DefaultTabsStory() {
  const [activeTab, setActiveTab] = useState('all');

  const tabs = [
    { id: 'all', label: 'Tümü', count: 24 },
    { id: 'stocks', label: 'Hisse Senetleri', count: 18 },
    { id: 'funds', label: 'TEFAS Fonları', count: 4 },
    { id: 'fx', label: 'Döviz & Altın', count: 2 },
  ];

  return (
    <div className="w-full max-w-xl space-y-4">
      <Tabs
        value={activeTab}
        onValueChange={setActiveTab}
        tabs={tabs}
        ariaLabel="Varlık Filtreleri"
      >
        <div className="text-text-secondary pt-4 text-xs">
          <TabsContent value="all">
            <div className="border-border-card bg-surface-card rounded-xl border p-4">
              Tüm varlıkların (24 adet) listelendiği genel görünüm.
            </div>
          </TabsContent>
          <TabsContent value="stocks">
            <div className="border-border-card bg-surface-card rounded-xl border p-4">
              BIST 100 hisse senetleri (18 adet).
            </div>
          </TabsContent>
          <TabsContent value="funds">
            <div className="border-border-card bg-surface-card rounded-xl border p-4">
              TEFAS yatırım fonları (4 adet).
            </div>
          </TabsContent>
          <TabsContent value="fx">
            <div className="border-border-card bg-surface-card rounded-xl border p-4">
              Döviz kurları ve fiziki altın pozisyonları (2 adet).
            </div>
          </TabsContent>
        </div>
      </Tabs>
    </div>
  );
}

export const DefaultTabs: Story = {
  render: () => <DefaultTabsStory />,
};

function TabsWithIconsStory() {
  const [activeTab, setActiveTab] = useState('portfolio');

  const tabs = [
    { id: 'portfolio', label: 'Portföy', icon: <PieChart className="h-4 w-4" /> },
    { id: 'signals', label: 'Sinyaller', icon: <TrendingUp className="h-4 w-4" />, count: 3 },
    { id: 'history', label: 'Geçmiş', icon: <History className="h-4 w-4" /> },
    { id: 'risk', label: 'Risk', icon: <Shield className="h-4 w-4" /> },
  ];

  return (
    <div className="w-full max-w-xl">
      <Tabs
        value={activeTab}
        onValueChange={setActiveTab}
        tabs={tabs}
        ariaLabel="Navigasyon Sekmeleri"
      />
    </div>
  );
}

export const TabsWithIcons: Story = {
  render: () => <TabsWithIconsStory />,
};
