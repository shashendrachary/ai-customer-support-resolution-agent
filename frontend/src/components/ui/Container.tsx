import type { HTMLAttributes } from 'react';

import { classNames } from '@utils/classNames';

export function Container({ className, ...props }: HTMLAttributes<HTMLDivElement>) {
  return (
    <div className={classNames('mx-auto w-full max-w-6xl px-4 sm:px-6', className)} {...props} />
  );
}
