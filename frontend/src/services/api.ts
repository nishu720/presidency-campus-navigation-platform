import type {
  AlgoType,
  AuthUser,
  CampusGraphSnapshot,
  ChatbotResponse,
  LanguageCode,
  RouteResponse,
  TimeSlotType,
  WeatherType,
  WeightMode,
} from "../types/campus";

const TOKEN_KEY = "pu_cc3d_token";
const USER_KEY = "pu_cc3d_user";

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function getStoredUser(): AuthUser | null {
  const raw = localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as AuthUser;
  } catch {
    return null;
  }
}

export function saveAuth(token: string, user: AuthUser) {
  localStorage.setItem(TOKEN_KEY, token);
  localStorage.setItem(USER_KEY, JSON.stringify(user));
}

export function clearAuth() {
  localStorage.removeItem(TOKEN_KEY);
  localStorage.removeItem(USER_KEY);
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(path, { ...options, headers });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) msg = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      // ignore non-json error
    }
    throw new Error(msg);
  }
  return (await res.json()) as T;
}

export const api = {
  // Public Campus & Navigation
  getGraph: () => request<CampusGraphSnapshot>("/api/campus/graph"),

  computeRoute: (payload: {
    source_id: string;
    destination_id: string;
    algo: AlgoType;
    weight_mode: WeightMode;
    congestion: number;
    weather: WeatherType;
    time_slot: TimeSlotType;
    language: LanguageCode;
    record_history?: boolean;
  }) => request<RouteResponse>("/api/navigation/route", { method: "POST", body: JSON.stringify(payload) }),

  computeIndoorRoute: (payload: {
    building_id: string;
    from_id: string;
    to_id: string;
    mode: "auto" | "stairs" | "lift";
  }) => request<any>("/api/navigation/indoor", { method: "POST", body: JSON.stringify(payload) }),

  // Chatbot & Multilingual Voice
  askChatbot: (payload: {
    query: string;
    language: LanguageCode;
    current_source: string;
    algo: AlgoType;
    weight_mode: WeightMode;
    congestion: number;
    weather: WeatherType;
    time_slot: TimeSlotType;
  }) => request<ChatbotResponse>("/api/chatbot/ask", { method: "POST", body: JSON.stringify(payload) }),

  getKnowledge: (category = "all") =>
    request<{ entries: any[] }>(`/api/chatbot/knowledge?category=${encodeURIComponent(category)}`),

  // Authentication
  login: (identifier: string, password: string, expected_role?: string) =>
    request<{ access_token: string; user: AuthUser }>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ identifier, password, expected_role }),
    }),

  register: (payload: {
    username: string;
    email: string;
    full_name: string;
    password: string;
    role: "student" | "faculty";
    department: string;
    reg_no: string;
  }) =>
    request<{ access_token: string; user: AuthUser }>("/api/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  requestPasswordReset: (identifier: string) =>
    request<{ message: string }>("/api/auth/request-reset", {
      method: "POST",
      body: JSON.stringify({ identifier }),
    }),

  confirmPasswordReset: (token: string, new_password: string) =>
    request<{ message: string }>("/api/auth/confirm-reset", {
      method: "POST",
      body: JSON.stringify({ token, new_password }),
    }),

  getMe: () => request<{ user: AuthUser }>("/api/auth/me"),

  updateMe: (payload: { full_name?: string; department?: string; reg_no?: string }) =>
    request<{ user: AuthUser }>("/api/auth/me", { method: "PUT", body: JSON.stringify(payload) }),

  // Student & Faculty Dashboard
  getUserDashboard: () => request<any>("/api/user/dashboard"),

  addFavorite: (node_id: string, label?: string) =>
    request<{ message: string }>("/api/user/favorites", {
      method: "POST",
      body: JSON.stringify({ node_id, label }),
    }),

  removeFavorite: (node_id: string) =>
    request<{ message: string }>(`/api/user/favorites/${encodeURIComponent(node_id)}`, {
      method: "DELETE",
    }),

  clearHistory: () => request<{ message: string }>("/api/user/history", { method: "DELETE" }),

  // Admin Control Centre
  getMonitoring: () => request<any>("/api/admin/monitoring"),

  getDsaTrace: (payload: {
    source_id: string;
    destination_id: string;
    algo: AlgoType;
    weight_mode: WeightMode;
    congestion: number;
    weather: WeatherType;
    time_slot: TimeSlotType;
  }) => request<any>("/api/navigation/dsa-trace", { method: "POST", body: JSON.stringify(payload) }),

  createNode: (payload: any) => request<any>("/api/admin/nodes", { method: "POST", body: JSON.stringify(payload) }),
  updateNode: (id: string, payload: any) =>
    request<any>(`/api/admin/nodes/${encodeURIComponent(id)}`, { method: "PUT", body: JSON.stringify(payload) }),
  deleteNode: (id: string) =>
    request<any>(`/api/admin/nodes/${encodeURIComponent(id)}`, { method: "DELETE" }),
  updateBuilding: (id: string, payload: any) =>
    request<any>(`/api/admin/buildings/${encodeURIComponent(id)}`, { method: "PUT", body: JSON.stringify(payload) }),

  createEdge: (payload: any) => request<any>("/api/admin/edges", { method: "POST", body: JSON.stringify(payload) }),
  updateEdge: (id: number, payload: any) =>
    request<any>(`/api/admin/edges/${id}`, { method: "PUT", body: JSON.stringify(payload) }),
  deleteEdge: (id: number) => request<any>(`/api/admin/edges/${id}`, { method: "DELETE" }),

  getDamageReports: () => request<{ reports: any[] }>("/api/admin/damage-reports"),
  createDamageReport: (payload: any) =>
    request<any>("/api/admin/damage-reports", { method: "POST", body: JSON.stringify(payload) }),
  updateDamageReport: (id: number, payload: any) =>
    request<any>(`/api/admin/damage-reports/${id}`, { method: "PUT", body: JSON.stringify(payload) }),

  getAdminUsers: () => request<{ users: AuthUser[] }>("/api/admin/users"),
  createAdminUser: (payload: any) =>
    request<any>("/api/admin/users", { method: "POST", body: JSON.stringify(payload) }),
  updateAdminUser: (id: number, payload: any) =>
    request<any>(`/api/admin/users/${id}`, { method: "PUT", body: JSON.stringify(payload) }),

  getAdminKnowledge: () => request<{ entries: any[] }>("/api/admin/knowledge"),
  createKnowledge: (payload: any) =>
    request<any>("/api/admin/knowledge", { method: "POST", body: JSON.stringify(payload) }),
  updateKnowledge: (id: number, payload: any) =>
    request<any>(`/api/admin/knowledge/${id}`, { method: "PUT", body: JSON.stringify(payload) }),
  deleteKnowledge: (id: number) => request<any>(`/api/admin/knowledge/${id}`, { method: "DELETE" }),

  getUnanswered: () => request<{ queries: any[] }>("/api/admin/unanswered"),
  resolveUnanswered: (id: number, payload: { resolved: boolean; admin_notes: string }) =>
    request<any>(`/api/admin/unanswered/${id}`, { method: "PUT", body: JSON.stringify(payload) }),

  createAnnouncement: (payload: { title: string; body: string; target_role: string; priority: string }) =>
    request<any>("/api/admin/announcements", { method: "POST", body: JSON.stringify(payload) }),
};
