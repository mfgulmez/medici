import React, { useState } from 'react';
import type { Meta, StoryObj } from '@storybook/react';
import { AgentChatDrawer } from '../components/agent/AgentChatDrawer';
import { ToolExecutionCard } from '../components/agent/ToolExecutionCard';
import { ProposedActionCard } from '../components/agent/ProposedActionCard';
import { Button } from '../components/ui/Button';
import { Sparkles } from 'lucide-react';

const meta: Meta<typeof AgentChatDrawer> = {
  title: 'Agent/AgentChatDrawer',
  component: AgentChatDrawer,
  tags: ['autodocs'],
};

export default meta;
type Story = StoryObj<typeof AgentChatDrawer>;

function AgentDrawerWrapper({ contextTicker }: { contextTicker?: string }) {
  const [isOpen, setIsOpen] = useState(true);

  return (
    <div className="flex min-h-[400px] items-center justify-center p-8">
      <Button variant="primary" onClick={() => setIsOpen(true)} className="gap-2">
        <Sparkles className="h-4 w-4" />
        AI Asistanı Aç
      </Button>

      <AgentChatDrawer
        isOpen={isOpen}
        onClose={() => setIsOpen(false)}
        contextTicker={contextTicker}
      />
    </div>
  );
}

export const Default: Story = {
  render: () => <AgentDrawerWrapper />,
};

export const WithTickerContext: Story = {
  render: () => <AgentDrawerWrapper contextTicker="THYAO" />,
};

export const ToolExecutionStates = {
  render: () => (
    <div className="max-w-md space-y-3 p-6">
      <h4 className="text-text-main text-sm font-bold">
        Araç Yürütme Kartları (ToolExecutionCard)
      </h4>
      <ToolExecutionCard toolName="get_stock_analysis" args={{ ticker: 'THYAO' }} state="running" />
      <ToolExecutionCard
        toolName="get_stock_analysis"
        args={{ ticker: 'THYAO' }}
        state="completed"
      />
      <ToolExecutionCard toolName="get_portfolio_allocation" state="running" />
      <ToolExecutionCard
        toolName="run_quick_backtest"
        args={{ ticker: 'BIMAS', days: 30 }}
        state="completed"
      />
      <ToolExecutionCard toolName="custom_engine" args={{ id: 42 }} state="error" />
    </div>
  ),
};

export const ProposedActionCards = {
  render: () => (
    <div className="max-w-md space-y-4 p-6">
      <h4 className="text-text-main text-sm font-bold">
        Önerilen İşlem Kartları (ProposedActionCard)
      </h4>
      <ProposedActionCard
        action="BUY"
        ticker="THYAO"
        quantity={25}
        price={284.5}
        amount={7112.5}
        reason="RSI aşırı satım bölgesinde ve trend desteğinde."
        onConfirm={async () => {
          await new Promise((r) => setTimeout(r, 600));
        }}
      />
      <ProposedActionCard
        action="SELL"
        ticker="GARAN"
        quantity={100}
        price={114.2}
        amount={11420}
        reason="Hedef fiyata ulaşıldı, kâr realizasyonu."
        onConfirm={async () => {
          await new Promise((r) => setTimeout(r, 600));
        }}
      />
      <ProposedActionCard
        action="HALT"
        reason="Piyasa volatilitesi risk limitlerini aştı, acil durdurma önerisi."
        onConfirm={async () => {
          await new Promise((r) => setTimeout(r, 600));
        }}
      />
    </div>
  ),
};
