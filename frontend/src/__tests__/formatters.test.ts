import { describe, expect, it } from 'vitest';
import { formatNumber, formatPercent, statusColorClass } from '@/utils/formatters';

describe('formatters', () => {
  it('formats numbers and percentages cleanly', () => {
    expect(formatNumber(123.456, 1)).toBe('123.5');
    expect(formatNumber(null)).toBe('—');
    expect(formatPercent(0.782)).toBe('78.2%');
    expect(formatPercent(undefined)).toBe('—');
  });

  it('returns distinct status classes for operational states', () => {
    expect(statusColorClass('Operational')).toContain('emerald');
    expect(statusColorClass('Warning')).toContain('amber');
    expect(statusColorClass('Critical')).toContain('red');
    expect(statusColorClass('Maintenance')).toContain('sky');
  });
});

