export type RoleCode = 'ADMIN' | 'BUSINESS_MANAGER' | 'DATA_ANALYST';

export interface Role {
  id: number;
  code: RoleCode;
  name: string;
  description: string;
  permissions: Record<string, boolean>;
}

export interface User {
  id: number;
  username: string;
  email: string;
  first_name: string;
  last_name: string;
  job_title: string;
  department: string;
  role: Role | null;
  is_active: boolean;
  last_activity_at: string | null;
  created_at: string;
}

export interface AuthTokens {
  access: string;
  refresh: string;
}

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface DataSource {
  id: number;
  name: string;
  source_type: 'CSV' | 'EXCEL' | 'REST_API' | 'DATABASE';
  connection_metadata: Record<string, unknown>;
  owner: number;
  owner_username: string;
  connection_status: 'ACTIVE' | 'INACTIVE' | 'ERROR' | 'PENDING';
  last_synced_at: string | null;
  created_at: string;
}

export interface Dataset {
  id: number;
  name: string;
  data_source: number | null;
  owner: number;
  owner_username: string;
  raw_file_path: string;
  processed_file_path: string;
  file_format: string;
  file_size_bytes: number;
  row_count: number | null;
  column_count: number | null;
  schema_metadata: Record<string, string>;
  processing_status: 'PENDING' | 'PROCESSING' | 'COMPLETED' | 'FAILED';
  uploaded_at: string;
  updated_at: string;
}

export interface DataProcessingRun {
  id: number;
  dataset: number;
  triggered_by: number | null;
  status: 'QUEUED' | 'RUNNING' | 'SUCCESS' | 'FAILED';
  rows_processed: number;
  rows_dropped: number;
  cleaning_summary: Record<string, unknown>;
  error_message: string;
  started_at: string;
  completed_at: string | null;
}

export interface DatasetPreview {
  dataset_id: number;
  total_rows: number;
  offset: number;
  limit: number;
  columns: string[];
  records: Record<string, unknown>[];
}

export interface DatasetKPIResponse {
  dataset_id: number;
  dataset_name: string;
  row_count: number;
  applied_filters: Record<string, string>;
  kpis: {
    total_revenue: number | null;
    total_sales: number | null;
    total_orders: number;
    average_order_value: number | null;
    profit: number | null;
    profit_margin: number | null;
    customer_count: number | null;
  };
  unavailable_kpis: string[];
  product_performance: Array<{ product: string; revenue: number }>;
  category_breakdown: Array<{ category: string; revenue: number }>;
  monthly_performance: Array<{ period: string; revenue: number }>;
}

export interface TrendResponse {
  dataset_id: number;
  trend_direction: 'increasing' | 'decreasing' | 'stable' | 'insufficient_data';
  growth_rate_pct: number | null;
  periods: Array<{ period: string; revenue: number }>;
}

export interface AIAnalyticsRun {
  id: number;
  dataset: number;
  analysis_type: string;
  model_name: string;
  model_version: string;
  metrics: Record<string, number>;
  results: Record<string, unknown>;
  executed_at: string;
}

export interface AIRecommendation {
  id: number;
  analysis: number;
  analysis_type: string;
  dataset_id: number;
  title: string;
  recommendation_text: string;
  priority: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  status: 'NEW' | 'REVIEWED' | 'IN_PROGRESS' | 'IMPLEMENTED' | 'DISMISSED';
  created_at: string;
}

export interface ReportItem {
  id: number;
  owner: number;
  owner_username: string;
  dataset: number | null;
  title: string;
  report_type: string;
  file_path: string;
  file_format: string;
  created_at: string;
}

export interface AlertItem {
  id: number;
  recipient: number;
  dataset: number | null;
  alert_type: string;
  severity: 'INFO' | 'WARNING' | 'HIGH' | 'CRITICAL';
  message: string;
  is_read: boolean;
  created_at: string;
  read_at: string | null;
}
