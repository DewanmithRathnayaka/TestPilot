import React from 'react';

type BadgeVariant =
  | 'completed'
  | 'passed'
  | 'failed'
  | 'skipped'
  | 'timed_out'
  | 'infrastructure_error'
  | 'error'
  | 'running'
  | 'Tested'
  | 'Validated'
  | 'Uploaded'
  | 'Valid'
  | 'Pending'
  | 'Invalid';

interface StatusBadgeProps {
  status: BadgeVariant | string;
  label?: string;
}

const STYLE_MAP: Record<string, string> = {
  completed: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  passed: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  Tested: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  Validated: 'bg-indigo-50 text-indigo-700 border-indigo-200',
  Valid: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  Uploaded: 'bg-sky-50 text-sky-700 border-sky-200',
  Pending: 'bg-amber-50 text-amber-700 border-amber-200',
  skipped: 'bg-amber-50 text-amber-700 border-amber-200',
  timed_out: 'bg-orange-50 text-orange-700 border-orange-200',
  running: 'bg-indigo-50 text-indigo-700 border-indigo-200',
  failed: 'bg-rose-50 text-rose-700 border-rose-200',
  error: 'bg-rose-50 text-rose-700 border-rose-200',
  Invalid: 'bg-rose-50 text-rose-700 border-rose-200',
  Archived: 'bg-slate-100 text-slate-600 border-slate-300',
  infrastructure_error: 'bg-purple-50 text-purple-700 border-purple-200',
};

export const StatusBadge: React.FC<StatusBadgeProps> = ({ status, label }) => {
  const styles = STYLE_MAP[status] ?? 'bg-slate-100 text-slate-700 border-slate-200';
  const display = label ?? status.replace(/_/g, ' ');

  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border capitalize ${styles}`}
    >
      {display}
    </span>
  );
};
