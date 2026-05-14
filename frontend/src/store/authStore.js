import { create } from 'zustand';
import api from '../lib/api';

const useAuthStore = create((set, get) => ({
  user: null,
  token: localStorage.getItem('token') || null,
  isAuthenticated: false,
  isLoading: true,
  error: null,

  setAuth: (user, token) => {
    if (token) {
      localStorage.setItem('token', token);
    }
    set({ user, token, isAuthenticated: !!user, isLoading: false, error: null });
  },

  logout: () => {
    localStorage.removeItem('token');
    localStorage.removeItem('refresh_token');
    set({ user: null, token: null, isAuthenticated: false, isLoading: false });
  },

  checkAuth: async () => {
    const token = localStorage.getItem('token');
    if (!token) {
      set({ isLoading: false, isAuthenticated: false });
      return;
    }

    try {
      const response = await api.get('/api/auth/me');
      set({ user: response.data, isAuthenticated: true, isLoading: false });
    } catch (error) {
      console.error('Auth check failed:', error);
      get().logout();
    }
  },

  login: async (email, password) => {
    set({ isLoading: true, error: null });
    try {
      const response = await api.post('/api/auth/login', { email, password });
      const { user, access_token, refresh_token } = response.data;
      localStorage.setItem('refresh_token', refresh_token);
      get().setAuth(user, access_token);
      return { success: true };
    } catch (error) {
      const errorMsg = error.response?.data?.detail || 'Login failed';
      set({ error: errorMsg, isLoading: false });
      return { success: false, error: errorMsg };
    }
  },
  
  signup: async (data) => {
    set({ isLoading: true, error: null });
    try {
      const response = await api.post('/api/auth/signup', data);
      const { user, access_token, refresh_token } = response.data;
      localStorage.setItem('refresh_token', refresh_token);
      get().setAuth(user, access_token);
      return { success: true };
    } catch (error) {
      let errorMsg = 'Signup failed';
      const detail = error.response?.data?.detail;
      if (Array.isArray(detail)) {
        errorMsg = detail.map(err => err.msg).join('; ');
      } else if (typeof detail === 'string') {
        errorMsg = detail;
      }
      set({ error: errorMsg, isLoading: false });
      return { success: false, error: errorMsg };
    }
  }
}));

export default useAuthStore;
