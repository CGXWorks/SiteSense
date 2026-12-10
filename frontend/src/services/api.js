import axios from 'axios';

const api = axios.create({ baseURL: '/api', timeout: 30000 });
api.interceptors.response.use(
  r => r,
  err => {
    console.error('API Error:', err.response?.data || err.message);
    return Promise.reject(err);
  }
);

export const dashboardAPI = {
  getStats: () => api.get('/dashboard/stats'),
  getProgressOverview: () => api.get('/dashboard/progress-overview'),
  getMonthlyPerformance: () => api.get('/dashboard/monthly-performance'),
};

export const projectsAPI = {
  getAll: (params) => api.get('/projects', { params }),
  getById: (id) => api.get(`/projects/${id}`),
  create: (data) => api.post('/projects', data),
  update: (id, data) => api.put(`/projects/${id}`, data),
  delete: (id) => api.delete(`/projects/${id}`),
};

export const ingestionAPI = {
  upload: (formData) => api.post('/ingestion/upload', formData, { headers: { 'Content-Type': 'multipart/form-data' } }),
  validate: (data) => api.post('/ingestion/validate', data),
  importData: (data) => api.post('/ingestion/import', data),
};

export const predictionsAPI = {
  predict: (data) => api.post('/predictions/predict', data),
  getHistory: () => api.get('/predictions/history'),
  getProjectHistory: (id) => api.get(`/predictions/history/${id}`),
  train: () => api.post('/predictions/train'),
};

export const simulationAPI = {
  simulate: (data) => api.post('/simulation/simulate', data),
  getHistory: () => api.get('/simulation/history'),
};

export const insightsAPI = {
  getInsights: (id) => api.get(`/insights/${id}`),
};

export const shapAPI = {
  getExplanation: (id) => api.get(`/shap/${id}`),
  getGlobalImportance: () => api.get('/shap/global/importance'),
};

export default api;
