import React from 'react';
import { AlertCircle, Inbox } from 'lucide-react';
import { Button } from './Button';

export const EmptyState: React.FC<{ title: string; description: string }> = ({
  title,
  description,
}) => (
  <div className="flex flex-col items-center justify-center rounded-xl border border-dashed border-charcoal-700 bg-charcoal-900/40 px-6 py-10 text-center">
    <Inbox className="h-9 w-9 text-slate-500 mb-3" />
    <p className="text-sm font-medium text-slate-200">{title}</p>
    <p className="mt-1 max-w-md text-xs text-slate-400">{description}</p>
  </div>
);

export const ErrorState: React.FC<{ message: string; onRetry?: () => void }> = ({
  message,
  onRetry,
}) => (
  <div className="flex flex-col items-center justify-center rounded-xl border border-red-500/30 bg-red-500/5 px-6 py-8 text-center">
    <AlertCircle className="h-8 w-8 text-red-400 mb-2" />
    <p className="text-sm font-medium text-red-300">Unable to load operational data</p>
    <p className="mt-1 text-xs text-slate-400">{message}</p>
    {onRetry && (
      <Button variant="secondary" size="sm" className="mt-4" onClick={onRetry}>
        Retry
      </Button>
    )}
  </div>
);

