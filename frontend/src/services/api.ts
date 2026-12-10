import axios from 'axios';
import type {
  AIAnalyticsRun,
  AIRecommendation,
  AlertItem,
  AuthTokens,
  DataProcessingRun,
  DataSource,
  Dataset,
  DatasetKPIResponse,
  DatasetPreview,
  PaginatedResponse,
  ReportItem,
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
  filters?: { start_date?: string; end_date?: string; category?: string; product?: string }
) {
  const params = new URLSearchParams();
  if (filters?.start_date) params.set('start_date', filters.start_date);
  if (filters?.end_date) params.set('end_date', filters.end_date);
  if (filters?.category) params.set('category', filters.category);
  if (filters?.product) params.set('product', filters.product);
  const query = params.toString() ? `?${params.toString()}` : '';
  const { data } = await apiClient.get<DatasetKPIResponse>(
    `/analytics/datasets/${datasetId}/kpis/${query}`
  );
  return data;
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

export async function fetchRecommendations(page = 1) {
  const { data } = await apiClient.get<PaginatedResponse<AIRecommendation>>(
    `/recommendations/?page=${page}`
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
  file_format: 'JSON' | 'CSV';
}) {
  const { data } = await apiClient.post<ReportItem>('/reports/generate/', payload);
  return data;
}

export async function downloadReportBlob(id: number) {
  const { data } = await apiClient.get<Blob>(`/reports/${id}/download/`, {
    responseType: 'blob',
  });
  return data;
}

export async function fetchAlerts(page = 1) {
  const { data } = await apiClient.get<PaginatedResponse<AlertItem>>(`/alerts/?page=${page}`);
  return data;
}

export async function fetchUnreadAlertCount() {
  const { data } = await apiClient.get<{ unread_count: number }>('/alerts/unread-count/');
  return data.unread_count;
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
