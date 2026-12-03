import React from 'react';
import { Loader2 } from 'lucide-react';

interface LoadingStateProps {
  message?: string;
}

export const LoadingState: React.FC<LoadingStateProps> = ({
  message = 'Loading data...',
}) => {
  return (
    <div className="bg-white rounded-xl border border-slate-200 p-10 flex flex-col items-center justify-center text-slate-500">
      <Loader2 className="w-6 h-6 animate-spin text-indigo-600 mb-2" />
      <p className="text-sm font-medium">{message}</p>
    </div>
  );
};
