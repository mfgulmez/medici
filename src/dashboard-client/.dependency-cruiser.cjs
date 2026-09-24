/** @type {import('dependency-cruiser').IConfiguration} */
module.exports = {
  forbidden: [
    {
      name: 'no-ui-importing-domains',
      comment: 'UI primitives must be domain-agnostic and cannot import widgets, pages, or modals.',
      severity: 'error',
      from: { path: '^src/components/ui' },
      to: { path: '^src/components/(dashboard|backtest|modals|strategies|agent)' },
    },
    {
      name: 'no-stores-importing-hooks',
      comment: 'Stores must not depend on React hooks or query pipelines.',
      severity: 'error',
      from: { path: '^src/stores' },
      to: { path: '^src/hooks' },
    },
    {
      name: 'no-hooks-importing-components',
      comment: 'Custom hooks must not import presentation components or modals.',
      severity: 'error',
      from: { path: '^src/hooks' },
      to: { path: '^src/components' },
    },
    {
      name: 'no-circular-dependencies',
      comment: 'Circular module dependencies are strictly prohibited.',
      severity: 'error',
      from: { path: '^src' },
      to: { circular: true },
    },
  ],
  options: {
    doNotFollow: { path: 'node_modules' },
    // tsConfig: { fileName: './tsconfig.json' },
  },
};
