import React from 'react';
import { cn } from '@/utils/cn';
import { statusColorClass } from '@/utils/formatters';

interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  status?: string;
}

export const Badge: React.FC<BadgeProps> = ({ status, className, children, ...props }) => (
  <span
    className={cn(
      'inline-flex items-center gap-1 rounded-md border px-2 py-0.5 text-xs font-medium',
      status ? statusColorClass(status) : 'bg-charcoal-800 text-slate-300 border-charcoal-600',
      className,
    )}
    {...props}
  >
    {children ?? status}
  </span>
);

