import axios from 'axios';
import type {
  AIAnalyticsRun,
  AIRecommendation,
  AdminMonitoringData,
  AdminUserSummary,
  AlertItem,
  AuditLogItem,
  AuthTokens,
  DataProcessingRun,
  DataSource,
  Dataset,
  DatasetKPIResponse,
  DatasetPreview,
  PaginatedResponse,
  QuarterlyAnalyticsResponse,
  ReportItem,
  Role,
  RoleCode,
  TrendResponse,
  User,
} from '../types/api';

const BASE_URL = import.meta.env.VITE_API_BASE_URL || '/api';

const apiClient = axios.create({
  baseURL: BASE_URL,
  timeout: 15000,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    if (error.response?.status === 401 && !originalRequest?._retry) {
      const refresh = localStorage.getItem('refresh_token');
      if (refresh && !originalRequest.url?.includes('/auth/token/refresh/')) {
        originalRequest._retry = true;
        try {
          const res = await axios.post<{ access: string; refresh?: string }>(
            `${BASE_URL}/auth/token/refresh/`,
            { refresh }
          );
          localStorage.setItem('access_token', res.data.access);
          if (res.data.refresh) {
            localStorage.setItem('refresh_token', res.data.refresh);
          }
          originalRequest.headers.Authorization = `Bearer ${res.data.access}`;
          return apiClient(originalRequest);
        } catch {
          localStorage.removeItem('access_token');
          localStorage.removeItem('refresh_token');
        }
      }
    }
    return Promise.reject(error);
  }
);

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  database: string;
  timestamp: string;
}

export async function fetchHealthStatus(): Promise<HealthResponse> {
  const { data } = await apiClient.get<HealthResponse>('/health/');
  return data;
}

export async function loginApi(username: string, password: string) {
  const { data } = await apiClient.post<{ user: User; tokens: AuthTokens }>('/auth/login/', {
    username,
    password,
  });
  return data;
}

export async function registerApi(payload: {
  username: string;
  email: string;
  password: string;
  password_confirm: string;
  role_code: 'BUSINESS_MANAGER' | 'DATA_ANALYST';
  first_name?: string;
  last_name?: string;
}) {
  const { data } = await apiClient.post<{ user: User; tokens: AuthTokens }>(
    '/auth/register/',
    payload
  );
  return data;
}

export async function logoutApi(refresh: string) {
  await apiClient.post('/auth/logout/', { refresh });
}

export async function fetchProfileApi() {
  const { data } = await apiClient.get<User>('/auth/profile/');
  return data;
}

export async function updateProfileApi(payload: Partial<User>) {
  const { data } = await apiClient.patch<User>('/auth/profile/', payload);
  return data;
}

export async function changePasswordApi(payload: {
  current_password: string;
  new_password: string;
  new_password_confirm: string;
}) {
  const { data } = await apiClient.post<{ detail: string }>('/auth/change-password/', payload);
  return data;
}

export async function fetchDataSources(page = 1) {
  const { data } = await apiClient.get<PaginatedResponse<DataSource>>(`/data-sources/?page=${page}`);
  return data;
}

export async function createDataSource(payload: {
  name: string;
  source_type: DataSource['source_type'];
  connection_metadata: Record<string, unknown>;
}) {
  const { data } = await apiClient.post<DataSource>('/data-sources/', payload);
  return data;
}

export async function checkDataSourceConnection(id: number) {
  const { data } = await apiClient.post<{ connection_status: string; message: string }>(
    `/data-sources/${id}/check-connection/`
  );
  return data;
}

export async function deleteDataSource(id: number) {
  await apiClient.delete(`/data-sources/${id}/`);
}

export async function fetchDatasets(page = 1) {
  const { data } = await apiClient.get<PaginatedResponse<Dataset>>(`/datasets/?page=${page}`);
  return data;
}

export async function uploadDataset(file: File, name?: string) {
  const form = new FormData();
  form.append('file', file);
  if (name) form.append('name', name);
  const { data } = await apiClient.post<Dataset>('/datasets/upload/', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return data;
}

export async function previewDataset(id: number, limit = 25, offset = 0) {
  const { data } = await apiClient.get<DatasetPreview>(
    `/datasets/${id}/preview/?limit=${limit}&offset=${offset}`
  );
  return data;
}

export async function runDatasetEtl(id: number, sync = true) {
  const { data } = await apiClient.post<DataProcessingRun>(
    `/datasets/${id}/run-etl/?sync=${sync}`,
    {}
  );
  return data;
}

export async function fetchDatasetRuns(id: number) {
  const { data } = await apiClient.get<DataProcessingRun[]>(`/datasets/${id}/runs/`);
  return data;
}

export async function deleteDataset(id: number) {
  await apiClient.delete(`/datasets/${id}/`);
}

export async function fetchDatasetKPIs(
  datasetId: number,
  filters?: {
    start_date?: string;
    end_date?: string;
    category?: string;
    product?: string;
    region?: string;
    year?: string;
    quarter?: string;
    month?: string;
  }
) {
  const params = new URLSearchParams();
  if (filters?.start_date) params.set('start_date', filters.start_date);
  if (filters?.end_date) params.set('end_date', filters.end_date);
  if (filters?.category) params.set('category', filters.category);
  if (filters?.product) params.set('product', filters.product);
  if (filters?.region) params.set('region', filters.region);
  if (filters?.year) params.set('year', filters.year);
  if (filters?.quarter) params.set('quarter', filters.quarter);
  if (filters?.month) params.set('month', filters.month);
  const query = params.toString() ? `?${params.toString()}` : '';
  const { data } = await apiClient.get<DatasetKPIResponse>(
    `/analytics/datasets/${datasetId}/kpis/${query}`
  );
  return data;
}

export async function fetchDatasetQuarterly(
  datasetId: number,
  filters?: { year?: string; category?: string; region?: string }
) {
  const params = new URLSearchParams();
  if (filters?.year) params.set('year', filters.year);
  if (filters?.category) params.set('category', filters.category);
  if (filters?.region) params.set('region', filters.region);
  const query = params.toString() ? `?${params.toString()}` : '';
  const { data } = await apiClient.get<QuarterlyAnalyticsResponse>(
    `/analytics/datasets/${datasetId}/quarterly/${query}`
  );
  return data;
}

export async function fetchDatasetChartBlob(datasetId: number, chartType: 'monthly' | 'quarterly') {
  const { data } = await apiClient.get<Blob>(
    `/analytics/datasets/${datasetId}/chart/?type=${chartType}`,
    { responseType: 'blob' }
  );
  return data;
}

export async function importDemoDataset(filename: string) {
  const { data } = await apiClient.post<Dataset>('/datasets/import-demo/', { filename });
  return data;
}

export async function fetchAdminUsers(params?: { search?: string; role?: string; is_active?: string }) {
  const q = new URLSearchParams();
  if (params?.search) q.set('search', params.search);
  if (params?.role) q.set('role', params.role);
  if (params?.is_active) q.set('is_active', params.is_active);
  const query = q.toString() ? `?${q.toString()}` : '';
  const { data } = await apiClient.get<PaginatedResponse<User>>(`/admin/users/${query}`);
  return data;
}

export async function createAdminUser(payload: {
  username: string;
  email: string;
  password: string;
  full_name: string;
  department: string;
  role_code: RoleCode;
  is_active: boolean;
}) {
  const { data } = await apiClient.post<User>('/admin/users/', payload);
  return data;
}

export async function updateAdminUser(
  id: number,
  payload: Partial<{
    first_name: string;
    last_name: string;
    email: string;
    department: string;
    is_active: boolean;
    role_code: RoleCode;
  }>
) {
  const { data } = await apiClient.patch<User>(`/admin/users/${id}/`, payload);
  return data;
}

export async function fetchAdminUserSummary() {
  const { data } = await apiClient.get<AdminUserSummary>('/admin/users/summary/');
  return data;
}

export async function fetchAdminRoles() {
  const { data } = await apiClient.get<PaginatedResponse<Role>>('/admin/roles/');
  return data;
}

export async function fetchAdminMonitoring() {
  const { data } = await apiClient.get<AdminMonitoringData>('/admin/monitoring/');
  return data;
}

export async function fetchAuditLogs(params?: {
  action?: string;
  entity?: string;
  start_date?: string;
  end_date?: string;
}) {
  const q = new URLSearchParams();
  if (params?.action) q.set('action', params.action);
  if (params?.entity) q.set('entity', params.entity);
  if (params?.start_date) q.set('start_date', params.start_date);
  if (params?.end_date) q.set('end_date', params.end_date);
  const query = q.toString() ? `?${q.toString()}` : '';
  const { data } = await apiClient.get<PaginatedResponse<AuditLogItem>>(`/audit-logs/${query}`);
  return data;
}

export async function exportAuditLogsBlob(params: {
  export_format: 'csv' | 'xlsx';
  action?: string;
  entity?: string;
  start_date?: string;
  end_date?: string;
}) {
  const q = new URLSearchParams();
  q.set('export_format', params.export_format);
  if (params.action) q.set('action', params.action);
  if (params.entity) q.set('entity', params.entity);
  if (params.start_date) q.set('start_date', params.start_date);
  if (params.end_date) q.set('end_date', params.end_date);
  const response = await apiClient.get<Blob>(`/audit-logs/export/?${q.toString()}`, {
    responseType: 'blob',
  });
  const disposition = response.headers['content-disposition'] as string | undefined;
  let filename: string | null = null;
  if (disposition) {
    const match = /filename="?([^";]+)"?/i.exec(disposition);
    if (match?.[1]) filename = match[1];
  }
  return { blob: response.data, filename };
}

export async function fetchDatasetTrends(datasetId: number) {
  const { data } = await apiClient.get<TrendResponse>(`/analytics/datasets/${datasetId}/trends/`);
  return data;
}

export async function fetchDatasetAnomalies(datasetId: number) {
  const { data } = await apiClient.get<{ dataset_id: number; count: number; results: AIAnalyticsRun[] }>(
    `/analytics/datasets/${datasetId}/anomalies/`
  );
  return data;
}

export async function fetchDatasetPredictions(datasetId: number) {
  const { data } = await apiClient.get<{
    dataset_id: number;
    is_prediction: boolean;
    count: number;
    predictions: AIAnalyticsRun[];
  }>(`/analytics/datasets/${datasetId}/predictions/`);
  return data;
}

export async function fetchRecommendations(page = 1, datasetId?: number) {
  const dsParam = datasetId ? `&dataset_id=${datasetId}` : '';
  const { data } = await apiClient.get<PaginatedResponse<AIRecommendation>>(
    `/recommendations/?page=${page}${dsParam}`
  );
  return data;
}

export async function updateRecommendationStatus(
  id: number,
  status: AIRecommendation['status']
) {
  const { data } = await apiClient.patch<AIRecommendation>(`/recommendations/${id}/`, { status });
  return data;
}

export async function fetchReports(page = 1) {
  const { data } = await apiClient.get<PaginatedResponse<ReportItem>>(`/reports/?page=${page}`);
  return data;
}

export async function generateReport(payload: {
  dataset: number;
  title: string;
  report_type: string;
  file_format: 'JSON' | 'CSV' | 'EXCEL';
}) {
  const { data } = await apiClient.post<ReportItem>('/reports/generate/', payload);
  return data;
}

export async function downloadReportBlob(id: number) {
  const response = await apiClient.get<Blob>(`/reports/${id}/download/`, {
    responseType: 'blob',
  });
  const disposition = response.headers['content-disposition'] as string | undefined;
  let filename: string | null = null;
  if (disposition) {
    const match = /filename="?([^";]+)"?/i.exec(disposition);
    if (match?.[1]) {
      filename = match[1];
    }
  }
  return { blob: response.data, filename };
}

export async function fetchAlerts(page = 1) {
  const { data } = await apiClient.get<PaginatedResponse<AlertItem>>(`/alerts/?page=${page}`);
  return data;
}

export async function fetchUnreadAlertCount() {
  const { data } = await apiClient.get<{ unread_count: number }>('/alerts/unread-count/');
  return data.unread_count;
}

export async function fetchUnreadAlerts() {
  const { data } = await apiClient.get<{ unread_count: number; results: AlertItem[] }>(
    '/alerts/unread/'
  );
  return data;
}

export async function markAlertRead(id: number) {
  const { data } = await apiClient.post<AlertItem>(`/alerts/${id}/mark-read/`);
  return data;
}

export async function markAllAlertsRead() {
  const { data } = await apiClient.post<{ marked_read: number }>('/alerts/mark-all-read/');
  return data;
}

export async function runDatasetForecast(
  datasetId: number,
  payload: { target_metric: 'revenue' | 'sales'; freq: 'D' | 'W' | 'M'; horizon: number }
) {
  const { data } = await apiClient.post<AIAnalyticsRun>(
    `/ml/datasets/${datasetId}/forecast/`,
    payload
  );
  return data;
}

export async function runDatasetAnomalies(datasetId: number) {
  const { data } = await apiClient.post<AIAnalyticsRun>(`/ml/datasets/${datasetId}/anomalies/`);
  return data;
}

export async function runDatasetRootCause(datasetId: number) {
  const { data } = await apiClient.post<AIAnalyticsRun>(`/ml/datasets/${datasetId}/root-cause/`);
  return data;
}

export async function runDatasetRecommendations(datasetId: number) {
  const { data } = await apiClient.post<AIRecommendation[]>(
    `/ml/datasets/${datasetId}/recommendations/`
  );
  return data;
}

export async function sendAssistantChat(payload: {
  question: string;
  dataset_id?: number;
  history?: Array<{ role: string; text: string }>;
}) {
  const { data } = await apiClient.post<{
    answer: string;
    provider: string;
    grounded: boolean;
  }>('/assistant/chat/', payload);
  return data;
}

export default apiClient;
