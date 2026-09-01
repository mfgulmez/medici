import type { Preview } from '@storybook/react';
import '../src/index.css';

const preview: Preview = {
  parameters: {
    actions: { argTypesRegex: '^on[A-Z].*' },
    controls: {
      matchers: {
        color: /(background|color)$/i,
        date: /Date$/i,
      },
    },
    backgrounds: {
      default: 'dark',
      values: [
        {
          name: 'dark',
          value: '#0B0F19',
        },
        {
          name: 'surface',
          value: '#151D2A',
        },
      ],
    },
  },
  decorators: [
    (Story) => {
      // Ensure dark theme class on wrapper
      return (
        <div className="dark bg-bg-app text-text-main min-h-screen p-6 font-sans antialiased">
          <Story />
        </div>
      );
    },
  ],
};

export default preview;
