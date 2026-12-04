import React from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight } from 'lucide-react';
import { ProjectActivityItem } from '../../types';
import { StatusBadge } from '../common/StatusBadge';
import { Button } from '../common/Button';
import { EmptyState } from '../common/EmptyState';

interface ProjectActivityTableProps {
  projects: ProjectActivityItem[];
}

export const ProjectActivityTable: React.FC<ProjectActivityTableProps> = ({
  projects,
}) => {
  const navigate = useNavigate();

  return (
    <section className="space-y-3" aria-label="Project activity breakdown">
      <div className="flex items-center justify-between">
        <div>
          <h2 className="text-lg font-semibold text-slate-900">
            Project Activity Breakdown
          </h2>
          <p className="text-xs text-slate-500">
            Aggregated executions and test counts per owned project
          </p>
        </div>
      </div>

      {projects.length === 0 ? (
        <EmptyState
          title="No projects yet"
          description="Upload a Python project ZIP archive to track per-project test activity."
          action={
            <Button size="sm" onClick={() => navigate('/projects')}>
              Go to My Projects
            </Button>
          }
        />
      ) : (
        <div className="bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-200 text-sm">
              <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-4 py-3">Project Name</th>
                  <th className="px-4 py-3">Executions</th>
                  <th className="px-4 py-3">Latest Run</th>
                  <th className="px-4 py-3">Passed Tests</th>
                  <th className="px-4 py-3">Failed Tests</th>
                  <th className="px-4 py-3">Latest Status</th>
                  <th className="px-4 py-3 text-right">Open</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {projects.map((proj) => (
                  <tr
                    key={proj.project_id}
                    className="hover:bg-slate-50/80 transition-colors"
                  >
                    <td className="px-4 py-3 font-medium text-slate-900 whitespace-nowrap">
                      {proj.project_name}
                    </td>
                    <td className="px-4 py-3 text-slate-700">
                      {proj.execution_count}
                    </td>
                    <td className="px-4 py-3 text-slate-500 whitespace-nowrap">
                      {proj.latest_execution_date
                        ? new Date(proj.latest_execution_date).toLocaleString()
                        : 'Never'}
                    </td>
                    <td className="px-4 py-3 text-emerald-700 font-medium">
                      {proj.passed_tests}
                    </td>
                    <td className="px-4 py-3 text-rose-600 font-medium">
                      {proj.failed_tests}
                    </td>
                    <td className="px-4 py-3 whitespace-nowrap">
                      {proj.latest_status ? (
                        <StatusBadge status={proj.latest_status} />
                      ) : (
                        <span className="text-xs text-slate-400">—</span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-right whitespace-nowrap">
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => navigate('/projects')}
                      >
                        Projects
                        <ArrowRight className="w-3.5 h-3.5" />
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  );
};
