import React from 'react';

interface StatCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: React.ReactNode;
  accentClass?: string;
}

export const StatCard: React.FC<StatCardProps> = ({
  title,
  value,
  subtitle,
  icon,
  accentClass = 'bg-indigo-50 text-indigo-600',
}) => {
  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs flex items-start justify-between gap-4">
      <div className="min-w-0">
        <p className="text-xs font-medium uppercase tracking-wider text-slate-500 truncate">
          {title}
        </p>
        <p className="mt-2 text-2xl font-bold text-slate-900">{value}</p>
        {subtitle && (
          <p className="mt-1 text-xs text-slate-500 truncate">{subtitle}</p>
        )}
      </div>
      <div className={`p-2.5 rounded-lg shrink-0 ${accentClass}`}>{icon}</div>
    </div>
  );
};
