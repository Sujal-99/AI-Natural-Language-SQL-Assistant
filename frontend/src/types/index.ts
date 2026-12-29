export type UserRole = "business_user" | "analyst" | "admin";

export interface User {
  id: number;
  name: string;
  email: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export interface DataSource {
  id: number;
  name: string;
  description: string;
  db_type: string;
  database_name: string;
  allowed_table_count?: number;
  host_ref?: string;
  is_active?: boolean;
}

export interface SchemaColumn {
  name: string;
  type: string;
}

export type SchemaTables = Record<string, SchemaColumn[]>;

export interface ChartMetadata {
  recommended: "bar" | "line" | "pie" | "table";
  available: string[];
  x_key: string;
  y_key: string;
}

export interface DashboardSummary {
  data_source_id: number;
  total_revenue: number;
  total_products: number;
  total_units_sold: number;
  top_product_name: string;
  top_product_revenue: number;
}

export interface AnalyticsQueryResult {
  query_id: number;
  status: "SUCCESS" | "CLARIFICATION_NEEDED";
  question: string;
  interpretation: string;
  assumptions: string[];
  clarification_needed: string | null;
  sql: string;
  answer: string;
  columns: string[];
  rows: Record<string, string | number | null>[];
  row_count: number;
  duration_ms: number;
  chart: ChartMetadata;
  referenced_tables?: string[];
  provider?: string;
}

export interface HistoryItem {
  id: number;
  user_name: string;
  user_email: string;
  data_source_id: number;
  question: string;
  interpretation: string;
  generated_sql: string;
  answer_summary: string;
  status: string;
  error_message: string;
  duration_ms: number;
  row_count: number;
  created_at: string;
  feedback_count: number;
  latest_feedback: "helpful" | "incorrect" | null;
}

export interface HistoryDetail extends HistoryItem {
  columns: string[];
  rows: Record<string, string | number | null>[];
  assumptions: string[];
  chart: ChartMetadata;
  feedbacks: {
    id: number;
    rating: string;
    comment: string;
    created_at: string;
  }[];
}

export interface AllowedObjectItem {
  id: number;
  data_source_id: number;
  schema_name: string;
  table_name: string;
  description: string;
  is_allowed: boolean;
}

export interface AuditLogItem {
  id: number;
  actor_user_id: number | null;
  actor_email: string;
  action: string;
  resource_type: string;
  resource_id: string;
  metadata: Record<string, unknown>;
  created_at: string;
}
