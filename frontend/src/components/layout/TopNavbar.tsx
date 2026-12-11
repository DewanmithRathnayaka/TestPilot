import React, { useEffect, useState } from 'react';
import { Menu, User } from 'lucide-react';
import { apiClient } from '../../api/client';

interface TopNavbarProps {
  onOpenSidebar: () => void;
  username?: string;
}

export const TopNavbar: React.FC<TopNavbarProps> = ({
  onOpenSidebar,
  username = 'User',
}) => {
  const [backendOnline, setBackendOnline] = useState<boolean | null>(null);

  useEffect(() => {
    let active = true;
    apiClient
      .get('/api/health')
      .then(() => {
        if (active) setBackendOnline(true);
      })
      .catch(() => {
        if (active) setBackendOnline(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <header className="sticky top-0 z-30 h-16 bg-white border-b border-slate-200 px-4 sm:px-6 lg:px-8 flex items-center justify-between gap-4">
      <div className="flex items-center gap-3 min-w-0">
        <button
          onClick={onOpenSidebar}
          className="lg:hidden p-2 rounded-lg text-slate-600 hover:bg-slate-100 cursor-pointer"
          aria-label="Open navigation menu"
        >
          <Menu className="w-5 h-5" />
        </button>
        <span className="text-sm font-medium text-slate-500 hidden sm:inline truncate">
          Automated Software Testing &amp; Reporting Platform
        </span>
      </div>

      <div className="flex items-center gap-3 shrink-0">
        <span
          className={`hidden md:inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium border ${
            backendOnline === false
              ? 'bg-rose-50 text-rose-700 border-rose-200'
              : 'bg-emerald-50 text-emerald-700 border-emerald-200'
          }`}
        >
          {backendOnline === false
            ? 'Backend Offline'
            : backendOnline === true
              ? 'Connected to FastAPI'
              : 'Checking API...'}
        </span>
        <div className="flex items-center gap-2 pl-2 border-l border-slate-200">
          <div className="w-8 h-8 rounded-full bg-indigo-100 text-indigo-700 flex items-center justify-center">
            <User className="w-4 h-4" />
          </div>
          <span className="text-sm font-medium text-slate-700 hidden sm:inline">
            {username}
          </span>
        </div>
      </div>
    </header>
  );
};
