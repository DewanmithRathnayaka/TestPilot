import React from 'react';
import {
  FolderGit2,
  PlayCircle,
  CheckCircle2,
  XCircle,
  Percent,
} from 'lucide-react';
import { StatCard } from '../common/StatCard';
import type {
  AnalyticsRange,
  AnalyticsSummary as AnalyticsSummaryData,
} from '../../types';

interface AnalyticsSummaryProps {
  summary: AnalyticsSummaryData;
  dateRange: AnalyticsRange;
}

const RANGE_LABELS: Record<AnalyticsRange, string> = {
  '7d': 'Last 7 days',
  '30d': 'Last 30 days',
  all: 'All history',
};

export const AnalyticsSummary: React.FC<AnalyticsSummaryProps> = ({
  summary,
  dateRange,
}) => {
  const periodLabel = RANGE_LABELS[dateRange];

  return (
    <section aria-label="Analytics summary KPIs">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4">
        <StatCard
          title="Total Projects"
          value={summary.total_projects.toLocaleString()}
          subtitle="Lifetime owned projects"
          icon={<FolderGit2 className="w-5 h-5" />}
          accentClass="bg-indigo-50 text-indigo-600"
        />
        <StatCard
          title="Test Executions"
          value={summary.total_executions.toLocaleString()}
          subtitle={`${periodLabel} (${summary.successful_executions} clean runs)`}
          icon={<PlayCircle className="w-5 h-5" />}
          accentClass="bg-sky-50 text-sky-600"
        />
        <StatCard
          title="Passed Tests"
          value={summary.passed_tests.toLocaleString()}
          subtitle={`Individual cases (${periodLabel})`}
          icon={<CheckCircle2 className="w-5 h-5" />}
          accentClass="bg-emerald-50 text-emerald-600"
        />
        <StatCard
          title="Failed Tests"
          value={summary.failed_tests.toLocaleString()}
          subtitle={`Assertion failures (${periodLabel})`}
          icon={<XCircle className="w-5 h-5" />}
          accentClass="bg-rose-50 text-rose-600"
        />
        <StatCard
          title="Test Success Rate"
          value={`${summary.success_rate.toFixed(1)}%`}
          subtitle="Passed / (Passed + Failed)"
          icon={<Percent className="w-5 h-5" />}
          accentClass="bg-amber-50 text-amber-600"
        />
      </div>
    </section>
  );
};
