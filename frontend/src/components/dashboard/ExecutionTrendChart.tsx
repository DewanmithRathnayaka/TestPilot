import React from 'react';
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { ExecutionTrendPoint } from '../../types';
import { AnalyticsEmptyState } from './AnalyticsEmptyState';

interface ExecutionTrendChartProps {
  data: ExecutionTrendPoint[];
}

export const ExecutionTrendChart: React.FC<ExecutionTrendChartProps> = ({ data }) => {
  const hasAnyActivity = data.some((d) => d.executions > 0);

  return (
    <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs flex flex-col">
      <div className="mb-4">
        <h2 className="text-base font-semibold text-slate-900">
          Execution Activity Trend
        </h2>
        <p className="text-xs text-slate-500">
          Daily test runs, clean runs, and runs containing failures
        </p>
      </div>

      {!hasAnyActivity ? (
        <AnalyticsEmptyState
          title="No execution activity in this range"
          description="Run Pytest on a project or select a wider date range to view execution trends."
        />
      ) : (
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data} margin={{ top: 8, right: 16, left: -12, bottom: 4 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis
                dataKey="date"
                tick={{ fontSize: 11, fill: '#64748b' }}
                tickFormatter={(val: string) => val.slice(5)}
              />
              <YAxis
                allowDecimals={false}
                tick={{ fontSize: 11, fill: '#64748b' }}
              />
              <Tooltip
                contentStyle={{
                  backgroundColor: '#ffffff',
                  borderColor: '#e2e8f0',
                  borderRadius: '0.5rem',
                  fontSize: '12px',
                }}
              />
              <Legend wrapperStyle={{ fontSize: '12px' }} />
              <Line
                type="monotone"
                dataKey="executions"
                name="Total Runs"
                stroke="#4f46e5"
                strokeWidth={2}
                dot={{ r: 3 }}
                activeDot={{ r: 5 }}
              />
              <Line
                type="monotone"
                dataKey="passed_executions"
                name="Clean Runs"
                stroke="#10b981"
                strokeWidth={2}
                dot={{ r: 3 }}
              />
              <Line
                type="monotone"
                dataKey="failed_executions"
                name="Runs w/ Failures"
                stroke="#f43f5e"
                strokeWidth={2}
                dot={{ r: 3 }}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
};
