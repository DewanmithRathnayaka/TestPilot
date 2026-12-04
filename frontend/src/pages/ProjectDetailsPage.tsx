import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  Archive,
  Trash2,
  Edit3,
  FlaskConical,
  Play,
  Eye,
  AlertTriangle,
  CheckCircle2,
  FolderGit2,
  FileCode2,
  PlayCircle,
} from 'lucide-react';
import { PageHeader } from '../components/common/PageHeader';
import { StatCard } from '../components/common/StatCard';
import { StatusBadge } from '../components/common/StatusBadge';
import { Button } from '../components/common/Button';
import { EmptyState } from '../components/common/EmptyState';
import { LoadingState } from '../components/common/LoadingState';
import { ConfirmDialog } from '../components/common/ConfirmDialog';
import { EditProjectModal } from '../components/projects/EditProjectModal';
import { projectApi } from '../api/projectApi';
import { executionApi } from '../api/executionApi';
import { extractApiErrorMessage } from '../api/client';
import {
  Project,
  ProjectAnalysisResponse,
  ProjectExecutionHistoryResponse,
} from '../types';

export const ProjectDetailsPage: React.FC = () => {
  const { projectId } = useParams<{ projectId: string }>();
  const navigate = useNavigate();
  const idNum = Number(projectId);

  const [project, setProject] = useState<Project | null>(null);
  const [history, setHistory] = useState<ProjectExecutionHistoryResponse | null>(null);
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [editOpen, setEditOpen] = useState(false);
  const [deleteConfirmOpen, setDeleteConfirmOpen] = useState(false);
  const [archiving, setArchiving] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [running, setRunning] = useState(false);
  const [analysis, setAnalysis] = useState<ProjectAnalysisResponse | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const loadData = useCallback(
    async (targetPage: number) => {
      if (!Number.isInteger(idNum) || idNum <= 0) {
        setError('Invalid project ID.');
        setLoading(false);
        return;
      }
      setLoading(true);
      setError(null);
      try {
        const [projRes, histRes] = await Promise.all([
          projectApi.getById(idNum),
          executionApi.listProjectExecutions(idNum, targetPage, 10),
        ]);
        setProject(projRes);
        setHistory(histRes);
      } catch (err) {
        setError(extractApiErrorMessage(err));
      } finally {
        setLoading(false);
      }
    },
    [idNum]
  );

  useEffect(() => {
    loadData(page);
  }, [page, loadData]);

  const handleSaveEdit = async (
    pid: number,
    payload: { name: string; description: string; language: string }
  ) => {
    try {
      const updated = await projectApi.update(pid, payload);
      setProject(updated);
      setNotice('Project details updated successfully.');
    } catch (err) {
      throw new Error(extractApiErrorMessage(err));
    }
  };

  const handleAnalyze = async () => {
    if (!project || analyzing) return;
    setAnalyzing(true);
    setActionError(null);
    setNotice(null);
    try {
      const res = await projectApi.analyze(project.id);
      setAnalysis(res);
      setNotice('Static AST analysis completed.');
      await loadData(page);
    } catch (err) {
      setActionError(extractApiErrorMessage(err));
    } finally {
      setAnalyzing(false);
    }
  };

  const handleRunTests = async () => {
    if (!project || running) return;
    setRunning(true);
    setActionError(null);
    try {
      const res = await executionApi.runTests(project.id);
      if (res.execution_id) {
        navigate(`/projects/${project.id}/executions/${res.execution_id}`);
      } else {
        await loadData(1);
      }
    } catch (err) {
      setActionError(extractApiErrorMessage(err));
    } finally {
      setRunning(false);
    }
  };

  const handleArchive = async () => {
    if (!project || archiving) return;
    setArchiving(true);
    setActionError(null);
    try {
      const updated = await projectApi.archive(project.id);
      setProject(updated);
      setNotice('Project archived. All historical execution records have been preserved.');
    } catch (err) {
      setActionError(extractApiErrorMessage(err));
    } finally {
      setArchiving(false);
    }
  };

  const handleConfirmDelete = async () => {
    if (!project || deleting) return;
    setDeleting(true);
    setActionError(null);
    try {
      await projectApi.remove(project.id);
      navigate('/projects');
    } catch (err) {
      setActionError(extractApiErrorMessage(err));
      setDeleteConfirmOpen(false);
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <Button variant="outline" size="sm" onClick={() => navigate('/projects')}>
          <ArrowLeft className="w-4 h-4" />
          Back to My Projects
        </Button>
      </div>

      {loading && <LoadingState message="Loading project details..." />}

      {!loading && error && (
        <div className="bg-rose-50 border border-rose-200 rounded-xl p-4 flex items-start gap-3 text-rose-800">
          <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5 text-rose-600" />
          <span className="text-sm">{error}</span>
        </div>
      )}

      {!loading && !error && project && (
        <>
          <PageHeader
            title={project.name}
            description={project.description || 'No description provided'}
            actions={
              <div className="flex flex-wrap items-center gap-2">
                <StatusBadge status={project.status} />
                <StatusBadge status={project.validation_status} />
                <Button variant="outline" size="sm" onClick={() => setEditOpen(true)}>
                  <Edit3 className="w-3.5 h-3.5" />
                  Edit
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={analyzing}
                  onClick={handleAnalyze}
                >
                  <FlaskConical className="w-3.5 h-3.5" />
                  {analyzing ? 'Analyzing...' : 'Analyze'}
                </Button>
                <Button
                  variant="primary"
                  size="sm"
                  disabled={running}
                  onClick={handleRunTests}
                >
                  <Play className="w-3.5 h-3.5" />
                  {running ? 'Running...' : 'Run Tests'}
                </Button>
                {project.status !== 'Archived' && (
                  <Button
                    variant="outline"
                    size="sm"
                    disabled={archiving}
                    onClick={handleArchive}
                    title="Archive project while preserving execution history"
                  >
                    <Archive className="w-3.5 h-3.5" />
                    Archive
                  </Button>
                )}
                <Button
                  variant="danger"
                  size="sm"
                  onClick={() => setDeleteConfirmOpen(true)}
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  Delete
                </Button>
              </div>
            }
          />

          {notice && (
            <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs flex items-center gap-2">
              <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
              <span>{notice}</span>
            </div>
          )}

          {actionError && (
            <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-800 text-xs flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-rose-600 shrink-0" />
              <span>{actionError}</span>
            </div>
          )}

          {/* Project Overview Metrics */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <StatCard
              title="Language"
              value={project.language}
              subtitle={`Created ${new Date(project.created_at).toLocaleDateString()}`}
              icon={<FolderGit2 className="w-5 h-5" />}
            />
            <StatCard
              title="Source Files"
              value={project.source_file_count}
              subtitle="Detected in src/"
              icon={<FileCode2 className="w-5 h-5" />}
              accentClass="bg-sky-50 text-sky-600"
            />
            <StatCard
              title="Test Files"
              value={project.test_file_count}
              subtitle="Detected in tests/"
              icon={<FlaskConical className="w-5 h-5" />}
              accentClass="bg-emerald-50 text-emerald-600"
            />
            <StatCard
              title="Total Executions"
              value={project.total_executions ?? history?.total ?? 0}
              subtitle={
                project.latest_execution_status
                  ? `Latest: ${project.latest_execution_status}`
                  : 'No runs yet'
              }
              icon={<PlayCircle className="w-5 h-5" />}
              accentClass="bg-amber-50 text-amber-600"
            />
          </div>

          {analysis && (
            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-2">
              <h2 className="text-sm font-semibold text-slate-900">
                Latest AST Analysis Summary
              </h2>
              <p className="text-xs text-slate-600">
                Candidate Tests: {analysis.test_function_count + analysis.test_method_count} •
                Syntax Errors: {analysis.syntax_error_count} •
                Framework: {analysis.test_framework}
              </p>
            </div>
          )}

          {/* Project Execution History */}
          <section className="space-y-3">
            <h2 className="text-lg font-semibold text-slate-900">
              Project Execution History
            </h2>

            {!history || history.items.length === 0 ? (
              <EmptyState
                title="No executions yet for this project"
                description='Click "Run Tests" above to execute Pytest inside the Docker sandbox.'
              />
            ) : (
              <>
                <div className="bg-white rounded-xl border border-slate-200 shadow-2xs overflow-hidden">
                  <div className="overflow-x-auto">
                    <table className="min-w-full divide-y divide-slate-200 text-sm">
                      <thead className="bg-slate-50 text-left text-xs font-semibold uppercase tracking-wider text-slate-500">
                        <tr>
                          <th className="px-4 py-3">Exec ID</th>
                          <th className="px-4 py-3">Date</th>
                          <th className="px-4 py-3">Total</th>
                          <th className="px-4 py-3">Passed</th>
                          <th className="px-4 py-3">Failed</th>
                          <th className="px-4 py-3">Duration</th>
                          <th className="px-4 py-3">Status</th>
                          <th className="px-4 py-3 text-right">Details</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {history.items.map((item) => (
                          <tr key={item.execution_id} className="hover:bg-slate-50/80">
                            <td className="px-4 py-3 font-mono text-xs text-slate-500">
                              #{item.execution_id}
                            </td>
                            <td className="px-4 py-3 text-slate-500 whitespace-nowrap">
                              {new Date(item.created_at).toLocaleString()}
                            </td>
                            <td className="px-4 py-3">{item.summary.total}</td>
                            <td className="px-4 py-3 text-emerald-700 font-medium">
                              {item.summary.passed}
                            </td>
                            <td className="px-4 py-3 text-rose-600 font-medium">
                              {item.summary.failed}
                            </td>
                            <td className="px-4 py-3 font-mono text-xs text-slate-600">
                              {item.duration_seconds}s
                            </td>
                            <td className="px-4 py-3 whitespace-nowrap">
                              <StatusBadge status={item.status} />
                            </td>
                            <td className="px-4 py-3 text-right whitespace-nowrap">
                              <Button
                                variant="outline"
                                size="sm"
                                onClick={() =>
                                  navigate(
                                    `/projects/${project.id}/executions/${item.execution_id}`
                                  )
                                }
                              >
                                <Eye className="w-3.5 h-3.5" />
                                View
                              </Button>
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>

                {history.total_pages > 1 && (
                  <div className="flex items-center justify-between">
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={page <= 1}
                      onClick={() => setPage((p) => Math.max(1, p - 1))}
                    >
                      ◀ Previous
                    </Button>
                    <span className="text-xs text-slate-500">
                      Page {history.page} of {history.total_pages}
                    </span>
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={page >= history.total_pages}
                      onClick={() => setPage((p) => p + 1)}
                    >
                      Next ▶
                    </Button>
                  </div>
                )}
              </>
            )}
          </section>
        </>
      )}

      <EditProjectModal
        project={editOpen ? project : null}
        onClose={() => setEditOpen(false)}
        onSave={handleSaveEdit}
      />

      <ConfirmDialog
        isOpen={deleteConfirmOpen}
        title="Permanently Delete Project?"
        message={`Deleting "${project?.name}" will permanently remove the project AND all ${
          project?.total_executions ?? 0
        } associated execution history records and PDF reports. Consider using Archive instead if you want to preserve history.`}
        confirmLabel="Delete Permanently"
        loading={deleting}
        onConfirm={handleConfirmDelete}
        onCancel={() => setDeleteConfirmOpen(false)}
      />
    </div>
  );
};
