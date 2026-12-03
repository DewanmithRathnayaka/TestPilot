import axios, { AxiosError } from 'axios';

export const TOKEN_STORAGE_KEY = 'testpilot_token';

const API_BASE_URL: string =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor: attach JWT Bearer token if present
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_STORAGE_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Response interceptor: handle expired/invalid tokens (401)
apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    const status = error.response?.status;
    const reqUrl = error.config?.url ?? '';
    if (status === 401 && !reqUrl.includes('/auth/login')) {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
      window.dispatchEvent(new CustomEvent('testpilot:unauthorized'));
    }
    return Promise.reject(error);
  }
);

/**
 * Translates Axios/FastAPI errors into clean, user-safe messages
 * without exposing stack traces, secrets, or internal filesystem paths.
 */
export function extractApiErrorMessage(err: unknown): string {
  if (axios.isAxiosError(err)) {
    if (err.code === 'ECONNABORTED') {
      return 'Request timed out. The server took too long to respond.';
    }
    if (!err.response) {
      return 'Network error: Unable to reach the TestPilot backend server.';
    }

    const { status, data } = err.response;
    const detail = (data as { detail?: unknown } | undefined)?.detail;

    if (typeof detail === 'string' && detail.trim().length > 0) {
      return detail;
    }
    if (Array.isArray(detail) && detail.length > 0) {
      // Pydantic 422 validation errors
      const first = detail[0] as { msg?: string; loc?: unknown[] };
      if (first?.msg) {
        const field = Array.isArray(first.loc) ? first.loc[first.loc.length - 1] : 'input';
        return `Validation error (${String(field)}): ${first.msg}`;
      }
    }

    switch (status) {
      case 400:
        return 'Bad request. Please check your input and try again.';
      case 401:
        return 'Session expired or invalid credentials. Please log in again.';
      case 403:
        return 'Access forbidden. You do not have permission for this resource.';
      case 404:
        return 'The requested resource was not found.';
      case 413:
        return 'File too large. Maximum allowed upload size is 10 MB.';
      case 422:
        return 'Validation failed. Please check the required fields.';
      case 500:
        return 'Internal server error. Please try again later.';
      default:
        return `Unexpected error (HTTP ${status}).`;
    }
  }

  if (err instanceof Error) {
    return err.message;
  }
  return 'An unexpected error occurred.';
}
