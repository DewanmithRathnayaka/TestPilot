import React, { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, Plus, Code2, Calendar, FlaskConical, Eye } from 'lucide-react';
import { PageHeader } from '../components/common/PageHeader';
import { Button } from '../components/common/Button';
import { StatusBadge } from '../components/common/StatusBadge';
import { EmptyState } from '../components/common/EmptyState';
import { MOCK_PROJECTS } from '../data/mockProjects';

export const ProjectsPage: React.FC = () => {
  const navigate = useNavigate();
  const [searchQuery, setSearchQuery] = useState('');
  const [notice, setNotice] = useState<string | null>(null);

  const filteredProjects = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    if (!q) return MOCK_PROJECTS;
    return MOCK_PROJECTS.filter(
      (p) =>
        p.name.toLowerCase().includes(q) ||
        p.description.toLowerCase().includes(q) ||
        p.language.toLowerCase().includes(q)
    );
  }, [searchQuery]);

  const showPlaceholderNotice = (msg: string) => {
    setNotice(msg);
    setTimeout(() => setNotice(null), 3500);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="My Projects"
        description="Manage uploaded Python projects, inspect static structure, and review test suites."
        actions={
          <Button
            onClick={() =>
              showPlaceholderNotice(
                'Upload Project clicked (Day 15 UI placeholder — real ZIP upload will be connected on Day 16).'
              )
            }
          >
            <Plus className="w-4 h-4" />
            Upload Project
          </Button>
        }
      />

      {notice && (
        <div className="p-3 rounded-lg bg-indigo-50 border border-indigo-200 text-indigo-800 text-sm">
          {notice}
        </div>
      )}

      {/* Search Bar */}
      <div className="relative max-w-md">
        <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
        <input
          type="text"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          placeholder="Search projects by name, description, or language..."
          className="w-full pl-9 pr-4 py-2 bg-white border border-slate-300 rounded-lg text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500"
        />
      </div>

      {/* Projects Grid */}
      {filteredProjects.length === 0 ? (
        <EmptyState
          title="No matching projects found"
          description="Try clearing your search filter or upload a new Python project archive."
          action={
            <Button variant="outline" size="sm" onClick={() => setSearchQuery('')}>
              Clear Search
            </Button>
          }
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {filteredProjects.map((project) => (
            <article
              key={project.id}
              className="bg-white rounded-xl border border-slate-200 p-5 shadow-2xs flex flex-col justify-between gap-4 hover:border-slate-300 transition-colors"
            >
              <div className="space-y-3">
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <span className="text-xs font-mono text-slate-400">
                      #{project.id}
                    </span>
                    <h2 className="text-base font-semibold text-slate-900 truncate">
                      {project.name}
                    </h2>
                  </div>
                  <StatusBadge status={project.status} />
                </div>

                <p className="text-sm text-slate-600 line-clamp-2">
                  {project.description}
                </p>

                <div className="flex flex-wrap items-center gap-3 text-xs text-slate-500 pt-1">
                  <span className="inline-flex items-center gap-1">
                    <Code2 className="w-3.5 h-3.5 text-indigo-500" />
                    {project.language}
                  </span>
                  <span className="inline-flex items-center gap-1">
                    <Calendar className="w-3.5 h-3.5 text-slate-400" />
                    {new Date(project.createdAt).toLocaleDateString()}
                  </span>
                </div>
              </div>

              <div className="pt-3 border-t border-slate-100 flex items-center justify-between gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() =>
                    showPlaceholderNotice(
                      `Analyze triggered for "${project.name}" (Day 15 UI placeholder).`
                    )
                  }
                >
                  <FlaskConical className="w-3.5 h-3.5" />
                  Analyze
                </Button>
                <Button
                  variant="primary"
                  size="sm"
                  onClick={() => navigate('/executions')}
                >
                  <Eye className="w-3.5 h-3.5" />
                  View Details
                </Button>
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  );
};
