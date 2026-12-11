import React from 'react';
import { Moon, Sun } from 'lucide-react';
import { useTheme } from '@/context/ThemeContext';

interface ThemeToggleProps {
  showLabel?: boolean;
}

export const ThemeToggle: React.FC<ThemeToggleProps> = ({ showLabel = false }) => {
  const { theme, toggleTheme } = useTheme();
  const nextTheme = theme === 'dark' ? 'light' : 'dark';
  const Icon = theme === 'dark' ? Sun : Moon;

  return (
    <button
      type="button"
      onClick={toggleTheme}
      aria-label={`Switch to ${nextTheme} theme`}
      title={`Switch to ${nextTheme} theme`}
      className="inline-flex h-9 items-center justify-center gap-2 rounded-md border border-charcoal-700 bg-charcoal-850 px-2.5 text-slate-300 transition-colors hover:border-gold-500/50 hover:text-gold-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-gold-500"
    >
      <Icon aria-hidden="true" className="h-4 w-4" />
      {showLabel && (
        <span className="text-xs font-medium">{theme === 'dark' ? 'Dark' : 'Light'}</span>
      )}
    </button>
  );
};
