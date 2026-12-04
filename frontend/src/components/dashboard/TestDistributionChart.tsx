import React from 'react';
import {
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
} from 'recharts';
import { TestDistributionItem } from '../../types';
import { AnalyticsEmptyState } from './AnalyticsEmptyState';

interface TestDistributionChartProps {
  data: TestDistributionItem[];
}

const OUTCOME_COLORS: Record<string, string> = {
  passed: '#10b981',
  failed: '#f43f5e',
  skipped: '#f59e0b',
  error: '#8b5cf6',
};

const OUTCOME_LABELS: Record<string, string> = {
  passed: 'Passed',
  failed: 'Failed',
  skipped: 'Skipped',
  error: 'Error',
};

export const TestDistributionChart: React.FC<TestDistributionChartProps> = ({
  data,
}) => {
  const totalCases = data.reduce((acc, item) => acc + item.count, 0);
  const chartData = data
    .filter((d) => d.count > 0)
    .map((d) => ({
      ...d,
      label: OUTCOME_LABELS[d.outcome] ?? d.outcome,
    }));

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs flex flex-col">
      <div className="mb-4">
        <h2 className="text-base font-semibold text-slate-900">
          Test Result Distribution
        </h2>
        <p className="text-xs text-slate-500">
          Individual test case outcomes from SQLite ({totalCases.toLocaleString()} total)
        </p>
      </div>

      {totalCases === 0 ? (
        <AnalyticsEmptyState
          title="No individual test cases recorded"
          description="Execute a project test suite to see Passed, Failed, Skipped, and Error breakdowns."
        />
      ) : (
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={chartData}
                dataKey="count"
                nameKey="label"
                cx="50%"
                cy="48%"
                innerRadius={56}
                outerRadius={88}
                paddingAngle={3}
              >
                {chartData.map((entry) => (
                  <Cell
                    key={entry.outcome}
                    fill={OUTCOME_COLORS[entry.outcome] ?? '#64748b'}
                  />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{
                  backgroundColor: '#ffffff',
                  borderColor: '#e2e8f0',
                  borderRadius: '0.5rem',
                  fontSize: '12px',
                }}
              />
              <Legend wrapperStyle={{ fontSize: '12px' }} />
            </PieChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
};
