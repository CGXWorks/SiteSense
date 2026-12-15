import axios from 'axios';

function getCookie(name) {
  if (typeof document === 'undefined') return '';
  const prefix = `${name}=`;
  const parts = document.cookie.split(';');
  for (const part of parts) {
    const trimmed = part.trim();
    if (trimmed.startsWith(prefix)) {
      return decodeURIComponent(trimmed.slice(prefix.length));
    }
  }
  return '';
}

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  withCredentials: true,
});

api.interceptors.request.use((config) => {
  const method = (config.method || 'get').toLowerCase();
  if (['post', 'put', 'patch', 'delete'].includes(method)) {
    const csrfToken = getCookie('sitesense_csrf_token');
    if (csrfToken) {
      config.headers = config.headers || {};
      config.headers['X-CSRF-Token'] = csrfToken;
    }
  }
  return config;
});

api.interceptors.response.use(
  (r) => r,
  (err) => {
    const status = err.response?.status;
    const reqUrl = err.config?.url || '';
    if (status === 401 && !reqUrl.includes('/auth/login') && !reqUrl.includes('/auth/me')) {
      window.dispatchEvent(new CustomEvent('auth:unauthorized'));
    }
    return Promise.reject(err);
  }
);

export const authAPI = {
  login: (data) => api.post('/auth/login', data),
  logout: () => api.post('/auth/logout'),
  me: () => api.get('/auth/me'),
};

export const adminAPI = {
  getUsers: (params) => api.get('/admin/users', { params }),
  createUser: (data) => api.post('/admin/users', data),
  getUser: (id) => api.get(`/admin/users/${id}`),
  updateUser: (id, data) => api.patch(`/admin/users/${id}`, data),
  deactivateUser: (id) => api.post(`/admin/users/${id}/deactivate`),
  getProjectAssignments: (projectId) => api.get(`/admin/projects/${projectId}/assignments`),
  assignProjectUser: (projectId, data) => api.post(`/admin/projects/${projectId}/assignments`, data),
  removeProjectAssignment: (projectId, assignmentId) =>
    api.delete(`/admin/projects/${projectId}/assignments/${assignmentId}`),
};

export const dashboardAPI = {
  getStats: () => api.get('/dashboard/stats'),
  getProgressOverview: () => api.get('/dashboard/progress-overview'),
  getMonthlyPerformance: () => api.get('/dashboard/monthly-performance'),
};

export const calendarsAPI = {
  getMetadata: () => api.get('/calendars/metadata'),
  getAll: () => api.get('/calendars'),
  create: (data) => api.post('/calendars', data),
  update: (id, data) => api.put(`/calendars/${id}`, data),
  delete: (id) => api.delete(`/calendars/${id}`),
};

export const projectsAPI = {
  getAll: (params) => api.get('/projects', { params }),
  getById: (id) => api.get(`/projects/${id}`),
  create: (data) => api.post('/projects', data),
  setup: (data) => api.post('/projects/setup', data),
  update: (id, data) => api.put(`/projects/${id}`, data),
  delete: (id) => api.delete(`/projects/${id}`),
  getSchedule: (id) => api.get(`/projects/${id}/schedule`),
  getBaselines: (id) => api.get(`/projects/${id}/baselines`),
  createBaseline: (id, data) => api.post(`/projects/${id}/baselines`, data),
  getActivities: (id) => api.get(`/projects/${id}/activities`),
  createActivity: (id, data) => api.post(`/projects/${id}/activities`, data),
  updateActivity: (id, activityId, data) => api.put(`/projects/${id}/activities/${activityId}`, data),
  deleteActivity: (id, activityId) => api.delete(`/projects/${id}/activities/${activityId}`),
  getDependencies: (id) => api.get(`/projects/${id}/dependencies`),
  createDependency: (id, data) => api.post(`/projects/${id}/dependencies`, data),
  deleteDependency: (id, depId) => api.delete(`/projects/${id}/dependencies/${depId}`),
};

export const ingestionAPI = {
  upload: (formData) =>
    api.post('/ingestion/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),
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

export const dailyReportsAPI = {
  getMetadata: () => api.get('/daily-reports/metadata'),
  list: (params) => api.get('/daily-reports', { params }),
  getById: (id) => api.get(`/daily-reports/${id}`),
  create: (data) => api.post('/daily-reports', data),
  update: (id, data) => api.put(`/daily-reports/${id}`, data),
  submit: (id) => api.post(`/daily-reports/${id}/submit`),
  adminList: (params) => api.get('/admin/daily-reports', { params }),
  adminGetById: (id) => api.get(`/admin/daily-reports/${id}`),
  adminReview: (id, data) => api.post(`/admin/daily-reports/${id}/review`, data),
  adminReturn: (id, data) => api.post(`/admin/daily-reports/${id}/return`, data),
};

export default api;
