import React from 'react';
import { Menu, User } from 'lucide-react';

interface TopNavbarProps {
  onOpenSidebar: () => void;
  username?: string;
}

export const TopNavbar: React.FC<TopNavbarProps> = ({
  onOpenSidebar,
  username = 'Student Developer',
}) => {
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
          Automated Software Testing & Reporting Platform
        </span>
      </div>

      <div className="flex items-center gap-3 shrink-0">
        <span className="hidden md:inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium bg-amber-50 text-amber-700 border border-amber-200">
          UI Preview (Mock Data)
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
