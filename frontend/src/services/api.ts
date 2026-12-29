import type {
  AllowedObjectItem,
  AnalyticsQueryResult,
  AuditLogItem,
  DashboardSummary,
  DataSource,
  HistoryDetail,
  HistoryItem,
  SchemaTables,
  User,
  UserRole,
} from "../types";

const BASE_URL = import.meta.env.VITE_API_BASE_URL || "";

export class ApiError extends Error {
  code: string;
  status: number;
  constructor(code: string, message: string, status: number) {
    super(message);
    this.code = code;
    this.status = status;
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = localStorage.getItem("dlite_token");
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${BASE_URL}${path}`, {
    ...options,
    headers,
  });

  const payload = await res.json().catch(() => null);
  if (!res.ok || !payload || payload.status === "error") {
    const code = payload?.error?.code || "REQUEST_FAILED";
    const message = payload?.error?.message || `Request failed with status ${res.status}`;
    throw new ApiError(code, message, res.status);
  }
  return payload.data as T;
}

export const api = {
  login(email: string, password: string) {
    return request<{ access_token: string; user: User }>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
  },
  register(name: string, email: string, password: string) {
    return request<{ access_token: string; user: User }>("/api/auth/register", {
      method: "POST",
      body: JSON.stringify({ name, email, password }),
    });
  },
  me() {
    return request<User>("/api/me");
  },
  getDataSources() {
    return request<{ items: DataSource[] }>("/api/data-sources");
  },
  getSchema(dataSourceId: number) {
    return request<{ data_source_id: number; tables: SchemaTables }>(
      `/api/data-sources/${dataSourceId}/schema`
    );
  },
  getSummary(dataSourceId: number) {
    return request<DashboardSummary>(`/api/analytics/summary?data_source_id=${dataSourceId}`);
  },
  runQuery(question: string, dataSourceId: number) {
    return request<AnalyticsQueryResult>("/api/analytics/query", {
      method: "POST",
      body: JSON.stringify({ question, data_source_id: dataSourceId }),
    });
  },
  getHistory(params: { scope?: string; status?: string; search?: string } = {}) {
    const qs = new URLSearchParams();
    if (params.scope) qs.set("scope", params.scope);
    if (params.status) qs.set("status_filter", params.status);
    if (params.search) qs.set("search", params.search);
    return request<{ items: HistoryItem[] }>(`/api/analytics/history?${qs.toString()}`);
  },
  getHistoryDetail(id: number) {
    return request<HistoryDetail>(`/api/analytics/history/${id}`);
  },
  submitFeedback(queryId: number, rating: "helpful" | "incorrect", comment: string) {
    return request<{ id: number; query_id: number; rating: string }>("/api/analytics/feedback", {
      method: "POST",
      body: JSON.stringify({ query_id: queryId, rating, comment }),
    });
  },
  adminGetDataSources() {
    return request<{ items: (DataSource & { allowed_objects: AllowedObjectItem[] })[] }>(
      "/api/admin/data-sources"
    );
  },
  adminSaveDataSource(data: {
    id?: number;
    name: string;
    description: string;
    db_type: "sqlite" | "postgresql";
    host_ref: string;
    database_name: string;
    is_active: boolean;
  }) {
    return request<DataSource>("/api/admin/data-sources", {
      method: "POST",
      body: JSON.stringify(data),
    });
  },
  adminGetAllowedObjects() {
    return request<{ items: AllowedObjectItem[] }>("/api/admin/allowed-objects");
  },
  adminToggleAllowedObject(id: number, isAllowed: boolean) {
    return request<AllowedObjectItem>(`/api/admin/allowed-objects/${id}`, {
      method: "PUT",
      body: JSON.stringify({ is_allowed: isAllowed }),
    });
  },
  adminGetUsers() {
    return request<{ items: User[] }>("/api/admin/users");
  },
  adminUpdateUser(id: number, data: { role?: UserRole; is_active?: boolean }) {
    return request<User>(`/api/admin/users/${id}`, {
      method: "PUT",
      body: JSON.stringify(data),
    });
  },
  adminGetAuditLogs() {
    return request<{ items: AuditLogItem[] }>("/api/admin/audit-logs");
  },
};
