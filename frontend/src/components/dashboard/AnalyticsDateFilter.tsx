import React from 'react';
import { Calendar } from 'lucide-react';
import { AnalyticsRange } from '../../types';

interface AnalyticsDateFilterProps {
  value: AnalyticsRange;
  onChange: (range: AnalyticsRange) => void;
  disabled?: boolean;
}

const OPTIONS: { key: AnalyticsRange; label: string }[] = [
  { key: '7d', label: 'Last 7 Days' },
  { key: '30d', label: 'Last 30 Days' },
  { key: 'all', label: 'All History' },
];

export const AnalyticsDateFilter: React.FC<AnalyticsDateFilterProps> = ({
  value,
  onChange,
  disabled = false,
}) => {
  return (
    <div className="inline-flex items-center gap-1.5 bg-white border border-slate-200 rounded-lg p-1 shadow-2xs">
      <span className="px-2 text-xs text-slate-400 inline-flex items-center gap-1">
        <Calendar className="w-3.5 h-3.5" />
        <span className="hidden sm:inline">Range:</span>
      </span>
      {OPTIONS.map((opt) => (
        <button
          key={opt.key}
          type="button"
          disabled={disabled}
          onClick={() => onChange(opt.key)}
          className={`px-2.5 py-1 rounded-md text-xs font-medium transition-colors cursor-pointer disabled:opacity-50 ${
            value === opt.key
              ? 'bg-indigo-600 text-white'
              : 'text-slate-600 hover:bg-slate-100'
          }`}
        >
          {opt.label}
        </button>
      ))}
    </div>
  );
};
