import type { HTMLAttributes } from 'react';

import { classNames } from '@utils/classNames';

export function Card({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div
      className={classNames('rounded-lg border border-border bg-panel p-6 shadow-sm', className)}
      {...props}
    />
  );
}
