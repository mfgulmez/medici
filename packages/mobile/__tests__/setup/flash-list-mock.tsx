import React from 'react';

export const FlashList = ({
  data,
  renderItem,
  ListEmptyComponent,
  ListHeaderComponent,
  testID,
  refreshControl,
  ...props
}: any) => {
  const header = typeof ListHeaderComponent === 'function' ? ListHeaderComponent() : ListHeaderComponent;
  const empty = typeof ListEmptyComponent === 'function' ? ListEmptyComponent() : ListEmptyComponent;

  return React.createElement(
    'FlashList',
    { testID: testID || 'flash-list', ...props },
    header,
    data && data.length > 0
      ? data.map((item: any, index: number) =>
          React.createElement(React.Fragment, { key: item.id || item.asset_code || index }, renderItem({ item, index }))
        )
      : empty
  );
};

export default { FlashList };
