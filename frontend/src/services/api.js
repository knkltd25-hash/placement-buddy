import axios from 'axios';

const API_BASE_URL = process.env.NODE_ENV === 'production' 
  ? '/api' 
  : process.env.REACT_APP_API_URL || 'http://localhost:8000';

// Create axios instance with base configuration
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Add request interceptor to include auth token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Add response interceptor to handle auth errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('token');
      localStorage.removeItem('username');
      window.location.href = '/';
    }
    return Promise.reject(error);
  }
);

export const authAPI = {
  login: async (username, password) => {
    const formData = new FormData();
    formData.append('username', username);
    formData.append('password', password);
    
    const response = await api.post('/token', formData, {
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
    });
    return response.data;
  },

  signup: async (username, password) => {
    const response = await api.post('/signup', { username, password });
    return response.data;
  },

  logout: async () => {
    try {
      const response = await api.post('/logout');
      localStorage.removeItem('token');
      localStorage.removeItem('username');
      return response.data;
    } catch (error) {
      // Even if the API call fails, clean up local storage
      localStorage.removeItem('token');
      localStorage.removeItem('username');
      throw error;
    }
  },

  getDomains: async () => {
    const response = await api.get('/domains');
    return response.data;
  },

  startInterview: async (domain, difficulty) => {
    const response = await api.post('/start', { domain, difficulty });
    return response.data;
  },

  submitAnswer: async (sessionId, answer) => {
    const response = await api.post('/next', { 
      session_id: sessionId, 
      answer 
    });
    return response.data;
  },

  getDashboard: async () => {
    const response = await api.get('/dashboard');
    return response.data;
  },

  analyzeResume: async (file) => {
    const formData = new FormData();
    formData.append('file', file);
    
    const response = await api.post('/resume-analysis', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  getCodeLanguages: async () => {
    const response = await api.get('/code-refresher/languages');
    return response.data;
  },

  getCodeProblems: async (language, difficulty) => {
    const response = await api.get(`/code-refresher/${language}/${difficulty}`);
    return response.data;
  },
};

export default api;
