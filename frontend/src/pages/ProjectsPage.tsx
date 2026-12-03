import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Search,
  Upload,
  Code2,
  Calendar,
  FlaskConical,
  Play,
  Trash2,
  AlertTriangle,
  CheckCircle2,
  X,
  Plus,
} from 'lucide-react';
import { PageHeader } from '../components/common/PageHeader';
import { Button } from '../components/common/Button';
import { StatusBadge } from '../components/common/StatusBadge';
import { EmptyState } from '../components/common/EmptyState';
import { LoadingState } from '../components/common/LoadingState';
import { projectApi } from '../api/projectApi';
import { executionApi } from '../api/executionApi';
import { extractApiErrorMessage } from '../api/client';
import { Project, ProjectAnalysisResponse } from '../types';

const MAX_ZIP_BYTES = 10 * 1024 * 1024; // 10 MB

export const ProjectsPage: React.FC = () => {
  const navigate = useNavigate();

  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [searchQuery, setSearchQuery] = useState('');

  // ZIP Upload State
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<number>(0);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploadSuccess, setUploadSuccess] = useState<string | null>(null);

  // Manual Create State
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [newName, setNewName] = useState('');
  const [newDesc, setNewDesc] = useState('');
  const [creating, setCreating] = useState(false);

  // Analysis & Execution State
  const [analyzingId, setAnalyzingId] = useState<number | null>(null);
  const [analysisModal, setAnalysisModal] = useState<ProjectAnalysisResponse | null>(null);
  const [runningId, setRunningId] = useState<number | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  const loadProjects = async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await projectApi.list();
      setProjects(list);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProjects();
  }, []);

  const filteredProjects = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return projects;
    return projects.filter(
      (p) =>
        p.name.toLowerCase().includes(q) ||
        (p.description ?? '').toLowerCase().includes(q) ||
        p.language.toLowerCase().includes(q)
    );
  }, [projects, searchQuery]);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setUploadError(null);
    setUploadSuccess(null);
    const file = e.target.files?.[0] ?? null;
    if (!file) {
      setSelectedFile(null);
      return;
    }
    if (!file.name.toLowerCase().endsWith('.zip')) {
      setUploadError('Only .zip archives are allowed.');
      setSelectedFile(null);
      return;
    }
    if (file.size > MAX_ZIP_BYTES) {
      setUploadError('ZIP file exceeds the 10 MB maximum limit.');
      setSelectedFile(null);
      return;
    }
    setSelectedFile(file);
  };

  const handleUploadZip = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) return;
    setUploading(true);
    setUploadProgress(0);
    setUploadError(null);
    setUploadSuccess(null);
    try {
      const created = await projectApi.uploadZip(selectedFile, setUploadProgress);
      setUploadSuccess(
        `Project "${created.name}" uploaded (${created.source_file_count} source files, ${created.test_file_count} test files).`
      );
      setSelectedFile(null);
      const input = document.getElementById('zip-upload-input') as HTMLInputElement | null;
      if (input) input.value = '';
      await loadProjects();
    } catch (err) {
      setUploadError(extractApiErrorMessage(err));
    } finally {
      setUploading(false);
    }
  };

  const handleCreateManual = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreating(true);
    setActionError(null);
    try {
      await projectApi.create({
        name: newName.trim(),
        description: newDesc.trim() || undefined,
        language: 'Python',
      });
      setNewName('');
      setNewDesc('');
      setShowCreateForm(false);
      await loadProjects();
    } catch (err) {
      setActionError(extractApiErrorMessage(err));
    } finally {
      setCreating(false);
    }
  };

  const handleAnalyze = async (projectId: number) => {
    setAnalyzingId(projectId);
    setActionError(null);
    try {
      const result = await projectApi.analyze(projectId);
      setAnalysisModal(result);
      await loadProjects();
    } catch (err) {
      setActionError(extractApiErrorMessage(err));
    } finally {
      setAnalyzingId(null);
    }
  };

  const handleRunTests = async (projectId: number) => {
    if (runningId !== null) return;
    setRunningId(projectId);
    setActionError(null);
    try {
      const res = await executionApi.runTests(projectId);
      await loadProjects();
      if (res.execution_id) {
        navigate(`/projects/${projectId}/executions/${res.execution_id}`);
      } else {
        navigate('/executions');
      }
    } catch (err) {
      setActionError(extractApiErrorMessage(err));
    } finally {
      setRunningId(null);
    }
  };

  const handleDelete = async (project: Project) => {
    if (!window.confirm(`Delete project "${project.name}" and its execution history?`)) {
      return;
    }
    setActionError(null);
    try {
      await projectApi.remove(project.id);
      setProjects((prev) => prev.filter((p) => p.id !== project.id));
    } catch (err) {
      setActionError(extractApiErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="My Projects"
        description="Upload Python project ZIP archives, inspect static AST structure, and run sandboxed tests."
        actions={
          <Button variant="outline" size="sm" onClick={() => setShowCreateForm((v) => !v)}>
            <Plus className="w-4 h-4" />
            {showCreateForm ? 'Close Form' : 'New Empty Project'}
          </Button>
        }
      />

      {actionError && (
        <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-rose-800 text-sm flex items-start gap-2">
          <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5 text-rose-600" />
          <span>{actionError}</span>
        </div>
      )}

      {/* Optional Manual Project Creation */}
      {showCreateForm && (
        <form
          onSubmit={handleCreateManual}
          className="bg-white rounded-xl border border-slate-200 p-5 space-y-3 shadow-2xs"
        >
          <h2 className="text-sm font-semibold text-slate-900">Create Project Record</h2>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <input
              type="text"
              required
              minLength={2}
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              placeholder="Project Name"
              className="px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
            <input
              type="text"
              value={newDesc}
              onChange={(e) => setNewDesc(e.target.value)}
              placeholder="Description (optional)"
              className="px-3 py-2 border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
            />
          </div>
          <Button type="submit" size="sm" disabled={creating}>
            {creating ? 'Creating...' : 'Create Project'}
          </Button>
        </form>
      )}

      {/* Secure ZIP Upload Card */}
      <form
        onSubmit={handleUploadZip}
        className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs space-y-3"
      >
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-2">
          <div>
            <h2 className="text-sm font-semibold text-slate-900">
              Upload Python Project (.ZIP)
            </h2>
            <p className="text-xs text-slate-500">
              Archive must include <code className="text-indigo-600">src/</code> and{' '}
              <code className="text-indigo-600">tests/</code> (max 10 MB). Validated securely on backend.
            </p>
          </div>
        </div>

        <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3">
          <input
            id="zip-upload-input"
            type="file"
            accept=".zip,application/zip"
            onChange={handleFileChange}
            className="text-sm text-slate-600 file:mr-3 file:py-2 file:px-3 file:rounded-lg file:border-0 file:text-xs file:font-semibold file:bg-indigo-50 file:text-indigo-700 hover:file:bg-indigo-100"
          />
          <Button type="submit" disabled={!selectedFile || uploading}>
            <Upload className="w-4 h-4" />
            {uploading ? `Uploading ${uploadProgress}%...` : 'Upload & Validate'}
          </Button>
        </div>

        {uploading && (
          <div className="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
            <div
              className="bg-indigo-600 h-2 transition-all"
              style={{ width: `${uploadProgress}%` }}
            />
          </div>
        )}

        {uploadError && (
          <div className="p-2.5 rounded-lg bg-rose-50 border border-rose-200 text-rose-800 text-xs">
            {uploadError}
          </div>
        )}
        {uploadSuccess && (
          <div className="p-2.5 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0" />
            <span>{uploadSuccess}</span>
          </div>
        )}
      </form>

      {/* Search Bar */}
      <div className="relative max-w-md">
        <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="Search projects..."
          className="w-full pl-9 pr-4 py-2 bg-white border border-slate-300 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
        />
      </div>

      {/* Loading / Error / Empty / Grid */}
      {loading && <LoadingState message="Loading your projects..." />}
      {!loading && error && (
        <div className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-rose-800 text-sm">
          {error}
        </div>
      )}
      {!loading && !error && filteredProjects.length === 0 && (
        <EmptyState
          title="No projects found"
          description={
            searchQuery
              ? 'No projects match your search query.'
              : 'Upload your first Python project ZIP archive above to get started.'
          }
        />
      )}

      {!loading && !error && filteredProjects.length > 0 && (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {filteredProjects.map((project) => (
            <article
              key={project.id}
              className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs flex flex-col justify-between gap-4"
            >
              <div className="space-y-2.5">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <span className="text-xs font-mono text-slate-400">#{project.id}</span>
                    <h2 className="text-base font-semibold text-slate-900 truncate">
                      {project.name}
                    </h2>
                  </div>
                  <StatusBadge status={project.validation_status} />
                </div>

                <p className="text-sm text-slate-600 line-clamp-2">
                  {project.description || 'No description provided'}
                </p>

                <div className="flex flex-wrap items-center gap-3 text-xs text-slate-500">
                  <span className="inline-flex items-center gap-1">
                    <Code2 className="w-3.5 h-3.5 text-indigo-500" />
                    {project.language}
                  </span>
                  <span>
                    📄 {project.source_file_count} src • 🧪 {project.test_file_count} tests
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <Calendar className="w-3.5 h-3.5 text-slate-400" />
                    {new Date(project.created_at).toLocaleDateString()}
                  </span>
                </div>
              </div>

              <div className="pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    disabled={analyzingId === project.id}
                    onClick={() => handleAnalyze(project.id)}
                  >
                    <FlaskConical className="w-3.5 h-3.5" />
                    {analyzingId === project.id ? 'Analyzing...' : 'Analyze'}
                  </Button>
                  <Button
                    variant="primary"
                    size="sm"
                    disabled={runningId !== null}
                    onClick={() => handleRunTests(project.id)}
                  >
                    <Play className="w-3.5 h-3.5" />
                    {runningId === project.id ? 'Running...' : 'Run Tests'}
                  </Button>
                </div>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => handleDelete(project)}
                  aria-label={`Delete ${project.name}`}
                >
                  <Trash2 className="w-3.5 h-3.5 text-rose-600" />
                </Button>
              </div>
            </article>
          ))}
        </div>
      )}

      {/* AST Analysis Result Modal */}
      {analysisModal && (
        <div
          className="fixed inset-0 z-50 bg-slate-900/60 flex items-center justify-center p-4"
          onClick={() => setAnalysisModal(null)}
        >
          <div
            className="bg-white rounded-2xl border border-slate-200 max-w-2xl w-full max-h-[85vh] overflow-y-auto p-6 space-y-4 shadow-xl"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-start justify-between gap-3">
              <div>
                <h3 className="text-lg font-bold text-slate-900">
                  Static Analysis: {analysisModal.project_name}
                </h3>
                <p className="text-xs text-slate-500">
                  Language: {analysisModal.language} • Framework: {analysisModal.test_framework}
                </p>
              </div>
              <button
                onClick={() => setAnalysisModal(null)}
                className="p-1.5 rounded-lg text-slate-400 hover:bg-slate-100 cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-center">
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <div className="text-xs text-slate-500">Structure</div>
                <div className="mt-1">
                  <StatusBadge status={analysisModal.structure_valid ? 'Valid' : 'Invalid'} />
                </div>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <div className="text-xs text-slate-500">Source Files</div>
                <div className="text-lg font-bold text-slate-900">
                  {analysisModal.source_file_count}
                </div>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <div className="text-xs text-slate-500">Test Files</div>
                <div className="text-lg font-bold text-slate-900">
                  {analysisModal.test_file_count}
                </div>
              </div>
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                <div className="text-xs text-slate-500">Candidate Tests</div>
                <div className="text-lg font-bold text-slate-900">
                  {analysisModal.test_function_count + analysisModal.test_method_count}
                </div>
              </div>
            </div>

            {analysisModal.syntax_error_count > 0 && (
              <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 space-y-1">
                <p className="text-xs font-semibold text-rose-800">
                  Syntax Errors ({analysisModal.syntax_error_count}):
                </p>
                {analysisModal.syntax_errors.map((se, i) => (
                  <p key={i} className="text-xs font-mono text-rose-700">
                    {se.file}:{se.line ?? '?'} — {se.message}
                  </p>
                ))}
              </div>
            )}

            {analysisModal.warnings.length > 0 && (
              <div className="p-3 rounded-lg bg-amber-50 border border-amber-200 space-y-1">
                <p className="text-xs font-semibold text-amber-800">Warnings:</p>
                {analysisModal.warnings.map((w, i) => (
                  <p key={i} className="text-xs text-amber-800">
                    • {w}
                  </p>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
