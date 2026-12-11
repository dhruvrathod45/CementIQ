export function formatNumber(val: number | null | undefined, decimals = 1): string {
  if (val === null || val === undefined || Number.isNaN(val)) return '—';
  return val.toLocaleString(undefined, {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

export function formatPercent(prob: number | null | undefined): string {
  if (prob === null || prob === undefined || Number.isNaN(prob)) return '—';
  return `${(prob * 100).toFixed(1)}%`;
}

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString(undefined, {
    month: 'short',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  });
}

export function statusColorClass(status: string): string {
  switch (status) {
    case 'Operational':
    case 'Completed':
    case 'RESOLVED':
    case 'LOW':
      return 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30';
    case 'Warning':
    case 'MEDIUM':
    case 'WARNING':
    case 'Scheduled':
    case 'ACKNOWLEDGED':
      return 'bg-amber-500/15 text-amber-400 border-amber-500/30';
    case 'Critical':
    case 'CRITICAL':
    case 'HIGH':
    case 'OPEN':
      return 'bg-red-500/15 text-red-400 border-red-500/30';
    case 'Maintenance':
    case 'In Progress':
      return 'bg-sky-500/15 text-sky-400 border-sky-500/30';
    default:
      return 'bg-slate-500/15 text-slate-300 border-slate-500/30';
  }
}

