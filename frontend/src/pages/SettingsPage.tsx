import React, { useState } from 'react';
import { LogOut, Palette, ShieldCheck, User } from 'lucide-react';
import { PageHeader } from '../components/common/PageHeader';
import { Button } from '../components/common/Button';

export const SettingsPage: React.FC = () => {
  const [themePreference, setThemePreference] = useState<'light' | 'system'>('light');
  const [notice, setNotice] = useState<string | null>(null);

  return (
    <div className="space-y-6 max-w-3xl">
      <PageHeader
        title="Settings"
        description="Manage your TestPilot account profile and interface preferences."
      />

      {notice && (
        <div className="p-3 rounded-lg bg-indigo-50 border border-indigo-200 text-indigo-800 text-sm">
          {notice}
        </div>
      )}

      {/* User Profile Card */}
      <section className="bg-white rounded-xl border border-slate-200 p-6 shadow-2xs space-y-4">
        <div className="flex items-center gap-3">
          <div className="w-11 h-11 rounded-full bg-indigo-100 text-indigo-700 flex items-center justify-center">
            <User className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-base font-semibold text-slate-900">
              Student Developer
            </h2>
            <p className="text-xs text-slate-500">
              student@university.edu • Role: Student / Evaluator
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2 border-t border-slate-100 text-sm">
          <div>
            <span className="text-xs font-medium text-slate-500 block">
              Account Status
            </span>
            <span className="font-medium text-emerald-700 inline-flex items-center gap-1 mt-0.5">
              <ShieldCheck className="w-4 h-4" /> Active (Mock Profile)
            </span>
          </div>
          <div>
            <span className="text-xs font-medium text-slate-500 block">
              Authentication Mode
            </span>
            <span className="font-medium text-slate-700 mt-0.5 block">
              JWT Bearer (Connected on Day 16)
            </span>
          </div>
        </div>
      </section>

      {/* Theme Preference */}
      <section className="bg-white rounded-xl border border-slate-200 p-6 shadow-2xs space-y-3">
        <div className="flex items-center gap-2">
          <Palette className="w-4 h-4 text-indigo-600" />
          <h2 className="text-base font-semibold text-slate-900">
            Theme Preference
          </h2>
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

      {/* Session / Logout */}
      <section className="bg-white rounded-xl border border-slate-200 p-6 shadow-2xs flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h2 className="text-base font-semibold text-slate-900">Session</h2>
          <p className="text-xs text-slate-500">
            Sign out of your TestPilot browser session.
          </p>
        </div>
        <Button
          variant="danger"
          size="sm"
          onClick={() =>
            setNotice(
              'Logout triggered from Settings (Day 15 UI placeholder — live token clear on Day 16).'
            )
          }
        >
          <LogOut className="w-4 h-4" />
          Logout
        </Button>
      </section>
    </div>
  );
};
