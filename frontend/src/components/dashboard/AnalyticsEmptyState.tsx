import React from 'react';
import { BarChart3 } from 'lucide-react';

interface AnalyticsEmptyStateProps {
  title: string;
  description: string;
}

export const AnalyticsEmptyState: React.FC<AnalyticsEmptyStateProps> = ({
  title,
  description,
}) => {
  return (
    <div className="h-64 flex flex-col items-center justify-center text-center px-4 text-slate-500">
      <div className="p-3 rounded-full bg-slate-100 text-slate-400 mb-3">
        <BarChart3 className="w-6 h-6" />
      </div>
      <p className="text-sm font-semibold text-slate-800">{title}</p>
      <p className="text-xs text-slate-500 mt-1 max-w-xs">{description}</p>
    </div>
  );
};
