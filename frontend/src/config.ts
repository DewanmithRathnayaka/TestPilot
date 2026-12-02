/**
 * TestPilot Frontend Configuration
 * Manages API endpoint URLs and global client settings.
 */
export const API_BASE_URL: string =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export const API_ENDPOINTS = {
  HEALTH: `${API_BASE_URL}/api/health`,
  INFO: `${API_BASE_URL}/api/info`,
  ROOT: `${API_BASE_URL}/api/`,
  GREETING: `${API_BASE_URL}/api/greeting`,
  TEST_MESSAGE: `${API_BASE_URL}/api/test-message`,
  PROJECTS: `${API_BASE_URL}/api/projects`,
  PROJECTS_UPLOAD: `${API_BASE_URL}/api/projects/upload`,
  PROJECT_ANALYZE: (id: number) => `${API_BASE_URL}/api/projects/${id}/analyze`,
  PROJECT_RUN_TESTS: (id: number) => `${API_BASE_URL}/api/projects/${id}/run-tests`,
  PROJECT_EXECUTIONS: (id: number) => `${API_BASE_URL}/api/projects/${id}/executions`,
  PROJECT_EXECUTION_DETAIL: (id: number, execId: number) => `${API_BASE_URL}/api/projects/${id}/executions/${execId}`,
  AUTH_REGISTER: `${API_BASE_URL}/api/auth/register`,
  AUTH_LOGIN: `${API_BASE_URL}/api/auth/login`,
  AUTH_ME: `${API_BASE_URL}/api/auth/me`,
  DOCKER_HEALTH: `${API_BASE_URL}/api/docker/health`,
};
