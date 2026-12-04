import { apiClient } from './client';
import { Project, ProjectAnalysisResponse } from '../types';

export interface CreateProjectPayload {
  name: string;
  description?: string;
  language?: string;
}

export interface UpdateProjectPayload {
  name?: string;
  description?: string;
  language?: string;
  status?: string;
}

export interface ProjectListParams {
  search?: string;
  language?: string;
  status?: string;
  sort?: 'newest' | 'oldest' | 'name_asc' | 'name_desc';
}

export const projectApi = {
  async list(params?: ProjectListParams): Promise<Project[]> {
    const res = await apiClient.get<Project[]>('/api/projects', { params });
    return res.data;
  },

  async getById(projectId: number): Promise<Project> {
    const res = await apiClient.get<Project>(`/api/projects/${projectId}`);
    return res.data;
  },

  async create(payload: CreateProjectPayload): Promise<Project> {
    const res = await apiClient.post<Project>('/api/projects', payload);
    return res.data;
  },

  async update(projectId: number, payload: UpdateProjectPayload): Promise<Project> {
    const res = await apiClient.put<Project>(`/api/projects/${projectId}`, payload);
    return res.data;
  },

  async archive(projectId: number): Promise<Project> {
    const res = await apiClient.post<Project>(`/api/projects/${projectId}/archive`);
    return res.data;
  },

  async uploadZip(
    file: File,
    onProgress?: (percent: number) => void
  ): Promise<Project> {
    const formData = new FormData();
    formData.append('file', file);

    const res = await apiClient.post<Project>('/api/projects/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      onUploadProgress: (evt) => {
        if (onProgress && evt.total) {
          onProgress(Math.round((evt.loaded * 100) / evt.total));
        }
      },
    });
    return res.data;
  },

  async analyze(projectId: number): Promise<ProjectAnalysisResponse> {
    const res = await apiClient.post<ProjectAnalysisResponse>(
      `/api/projects/${projectId}/analyze`
    );
    return res.data;
  },

  async remove(projectId: number): Promise<void> {
    await apiClient.delete(`/api/projects/${projectId}`);
  },
};
