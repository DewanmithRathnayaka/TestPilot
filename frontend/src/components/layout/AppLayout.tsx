import React, { useState } from 'react';
import { Outlet } from 'react-router-dom';
import { Sidebar } from './Sidebar';
import { TopNavbar } from './TopNavbar';

export const AppLayout: React.FC = () => {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [logoutMessage, setLogoutMessage] = useState<string | null>(null);

  const handleLogout = () => {
    setSidebarOpen(false);
    setLogoutMessage(
      'Logout clicked (Day 15 UI placeholder — live JWT session sign-out will be wired on Day 16).'
    );
    setTimeout(() => setLogoutMessage(null), 4000);
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <Sidebar
        isOpen={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        onLogout={handleLogout}
      />

      <div className="lg:pl-64 flex flex-col min-h-screen">
        <TopNavbar onOpenSidebar={() => setSidebarOpen(true)} />

        {logoutMessage && (
          <div className="mx-4 sm:mx-6 lg:mx-8 mt-4 p-3 rounded-lg bg-indigo-50 border border-indigo-200 text-indigo-800 text-sm">
            {logoutMessage}
          </div>
        )}

        <main className="flex-1 px-4 sm:px-6 lg:px-8 py-6 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
};
