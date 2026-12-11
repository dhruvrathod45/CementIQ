import React from 'react';
import { cn } from '@/utils/cn';

export const Input = React.forwardRef<
  HTMLInputElement,
  React.InputHTMLAttributes<HTMLInputElement>
>(({ className, ...props }, ref) => (
  <input
    ref={ref}
    className={cn(
      'w-full rounded-lg border border-charcoal-600 bg-charcoal-900 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-500 focus:border-gold-500 focus:outline-none focus:ring-1 focus:ring-gold-500/40',
      className,
    )}
    {...props}
  />
));
Input.displayName = 'Input';

export const Select = React.forwardRef<
  HTMLSelectElement,
  React.SelectHTMLAttributes<HTMLSelectElement>
>(({ className, children, ...props }, ref) => (
  <select
    ref={ref}
    className={cn(
      'w-full rounded-lg border border-charcoal-600 bg-charcoal-900 px-3 py-2 text-sm text-slate-100 focus:border-gold-500 focus:outline-none focus:ring-1 focus:ring-gold-500/40',
      className,
    )}
    {...props}
  >
    {children}
  </select>
));
Select.displayName = 'Select';

