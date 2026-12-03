import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { LogOut, Palette, ShieldCheck, User } from 'lucide-react';
import { PageHeader } from '../components/common/PageHeader';
import { Button } from '../components/common/Button';
import { useAuth } from '../context/AuthContext';

export const SettingsPage: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [themePreference, setThemePreference] = useState<'light' | 'system'>('light');

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="space-y-6 max-w-3xl">
      <PageHeader
        title="Settings"
        description="Manage your TestPilot account profile and interface preferences."
      />

      <section className="bg-white rounded-xl border border-slate-200 p-6 shadow-2xs space-y-4">
        <div className="flex items-center gap-3">
          <div className="w-11 h-11 rounded-full bg-indigo-100 text-indigo-700 flex items-center justify-center">
            <User className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-base font-semibold text-slate-900">
              {user?.username ?? 'Authenticated User'}
            </h2>
            <p className="text-xs text-slate-500">
              {user?.email} • User ID: #{user?.id}
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2 border-t border-slate-100 text-sm">
          <div>
            <span className="text-xs font-medium text-slate-500 block">
              Account Status
            </span>
            <span className="font-medium text-emerald-700 inline-flex items-center gap-1 mt-0.5">
              <ShieldCheck className="w-4 h-4" /> Authenticated via JWT
            </span>
          </div>
          <div>
            <span className="text-xs font-medium text-slate-500 block">
              Member Since
            </span>
            <span className="font-medium text-slate-700 mt-0.5 block">
              {user?.created_at ? new Date(user.created_at).toLocaleDateString() : '—'}
            </span>
          </div>
        </div>
      </section>

      <section className="bg-white rounded-xl border border-slate-200 p-6 shadow-2xs space-y-3">
        <div className="flex items-center gap-2">
          <Palette className="w-4 h-4 text-indigo-600" />
          <h2 className="text-base font-semibold text-slate-900">Theme Preference</h2>
        </div>
        <p className="text-xs text-slate-500">
          Light SaaS theme is enabled by default for readability during code and report inspection.
        </p>
        <div className="flex gap-2 pt-1">
          {(['light', 'system'] as const).map((mode) => (
            <button
              key={mode}
              onClick={() => setThemePreference(mode)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium border capitalize cursor-pointer ${
                themePreference === mode
                  ? 'bg-indigo-600 text-white border-indigo-600'
                  : 'bg-white text-slate-600 border-slate-300 hover:bg-slate-50'
              }`}
            >
              {mode} Theme
            </button>
          ))}
        </div>
      </section>

      <section className="bg-white rounded-xl border border-slate-200 p-6 shadow-2xs flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-base font-semibold text-slate-900">Session</h2>
          <p className="text-xs text-slate-500">
            Clear your JWT token and sign out of TestPilot.
          </p>
        </div>
        <Button variant="danger" size="sm" onClick={handleLogout}>
          <LogOut className="w-4 h-4" />
          Logout
        </Button>
      </section>
    </div>
  );
};
