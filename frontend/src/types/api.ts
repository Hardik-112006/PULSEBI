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
  full_name?: string;
  job_title: string;
  department: string;
  role: Role | null;
  is_active: boolean;
  date_joined?: string;
  last_activity_at: string | null;
  created_at: string;
}

export interface AdminUserSummary {
  total_users: number;
  active_users: number;
  role_counts: Record<RoleCode, number>;
}

export interface AdminMonitoringData {
  users: { total: number; active: number };
  data_sources: { total: number; active: number };
  datasets: { total: number; completed: number; failed: number };
  etl_runs: {
    total: number;
    success: number;
    failed: number;
    recent: Array<{
      id: number;
      dataset__name: string;
      triggered_by__username: string | null;
      status: string;
      rows_processed: number;
      rows_dropped: number;
      started_at: string;
    }>;
  };
  ml_runs: {
    total: number;
    recent: Array<{
      id: number;
      dataset__name: string;
      triggered_by__username: string | null;
      analysis_type: string;
      model_name: string;
      executed_at: string;
    }>;
  };
}

export interface AuditLogItem {
  id: number;
  user: number | null;
  username: string;
  action: string;
  entity: string;
  entity_id: string;
  metadata: Record<string, unknown>;
  ip_address: string | null;
  timestamp: string;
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

export interface PeriodMetrics {
  period: string;
  total_revenue: number | null;
  total_sales: number | null;
  total_quantity: number | null;
  total_orders: number;
  average_order_value: number | null;
  profit: number | null;
  profit_margin: number | null;
  customer_count: number | null;
  revenue_growth_pct: number | null;
  order_growth_pct: number | null;
}

export interface QuarterComparison {
  from_period: string;
  to_period: string;
  revenue_delta: number;
  revenue_growth_pct: number | null;
  order_growth_pct: number | null;
}

export interface QuarterlyAnalyticsResponse {
  dataset_id: number;
  dataset_name: string;
  applied_filters: Record<string, string | number>;
  returned_orders_excluded: number;
  quarters: PeriodMetrics[];
  comparisons: {
    q1_vs_q2: QuarterComparison | null;
    q2_vs_q3: QuarterComparison | null;
    q3_vs_q4: QuarterComparison | null;
    current_vs_previous: QuarterComparison | null;
    same_quarter_yoy: QuarterComparison[];
  };
}

export interface DatasetKPIResponse {
  dataset_id: number;
  dataset_name: string;
  row_count: number;
  returned_orders_excluded?: number;
  applied_filters: Record<string, string | number>;
  kpis: {
    total_revenue: number | null;
    total_sales: number | null;
    total_orders: number;
    average_order_value: number | null;
    profit: number | null;
    profit_margin: number | null;
    customer_count: number | null;
    revenue_growth_pct?: number | null;
    sales_growth_pct?: number | null;
    order_growth_pct?: number | null;
    customer_growth_pct?: number | null;
  };
  kpi_improvements?: Array<{
    metric: string;
    previous_value: number;
    current_value: number;
    growth_pct: number | null;
  }>;
  unavailable_kpis: string[];
  product_performance: Array<{ product: string; revenue: number; profit?: number; profit_margin?: number | null }>;
  bottom_products?: Array<{ product: string; revenue: number; profit?: number; profit_margin?: number | null }>;
  category_breakdown: Array<{ category: string; revenue: number; profit?: number; profit_margin?: number | null }>;
  regional_breakdown?: Array<{ region: string; revenue: number; profit?: number; profit_margin?: number | null }>;
  monthly_performance: Array<{ period: string; revenue: number; sales?: number }>;
  quarterly_performance?: PeriodMetrics[];
  yearly_performance?: PeriodMetrics[];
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
