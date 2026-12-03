import { apiClient } from './client';
import { TokenResponse, UserProfile } from '../types';

export interface RegisterPayload {
  username: string;
  email: string;
  password: string;
}

export interface LoginPayload {
  username: string;
  password: string;
}

export const authApi = {
  async register(payload: RegisterPayload): Promise<UserProfile> {
    const res = await apiClient.post<UserProfile>('/api/auth/register', payload);
    return res.data;
  },

  async login(payload: LoginPayload): Promise<TokenResponse> {
    // FastAPI OAuth2PasswordRequestForm expects application/x-www-form-urlencoded
    const form = new URLSearchParams();
    form.append('username', payload.username);
    form.append('password', payload.password);

    const res = await apiClient.post<TokenResponse>('/api/auth/login', form, {
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    });
    return res.data;
  },

  async me(): Promise<UserProfile> {
    const res = await apiClient.get<UserProfile>('/api/auth/me');
    return res.data;
  },
};
