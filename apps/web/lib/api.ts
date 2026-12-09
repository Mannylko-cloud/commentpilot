const API_URL = process.env.API_URL ?? "http://127.0.0.1:8000";

export type AutomationItem = {
  type: string;
  label: string;
  tag: string;
  icon: string;
  description: string;
  enabled: boolean;
  mode: "approval" | "automatic";
  config: Record<string, unknown>;
  updated_at: string | null;
};

export type AutomationsResponse = {
  items: AutomationItem[];
  enabled_count: number;
  total_count: number;
};

export type OverviewResponse = {
  stats: {
    total_comments: number;
    auto_replies: number;
    total_dms: number;
    bookings: number;
    awaiting_approval: number;
    enabled_automations: number;
    connected_accounts: number;
  };
  recent_activity: {
    id: number;
    action_type: string;
    status: string;
    reason: string | null;
    text: string | null;
    created_at: string;
  }[];
  honest_note: string;
};

export type StatusResponse = {
  instagram: {
    account_connected: boolean;
    connected_username: string | null;
    meta_app_configured: boolean;
    webhook_configured: boolean;
    token_present: boolean;
    permissions: { scope: string; state: string }[];
    note: string;
  };
  ai: { provider: string; configured: boolean };
  limits: { daily_send_cap: number };
};

export type SessionUser = {
  id: string;
  email: string;
  name: string | null;
  role: "user" | "admin";
  is_active: boolean;
  created_at: string | null;
  last_login_at: string | null;
};

export type MeResponse = { user: SessionUser };

async function getJson<T>(path: string, cookie?: string): Promise<T | null> {
  try {
    const response = await fetch(`${API_URL}${path}`, {
      cache: "no-store",
      headers: cookie ? { cookie } : undefined,
    });
    if (!response.ok) {
      console.error(`API ${path} -> ${response.status}`);
      return null;
    }
    return (await response.json()) as T;
  } catch (error) {
    console.error(`API ${path} unreachable:`, error);
    return null;
  }
}

export const api = {
  me: (cookie?: string) => getJson<MeResponse>("/api/v1/auth/me", cookie),
  status: (cookie?: string) => getJson<StatusResponse>("/api/v1/status", cookie),
  overview: (cookie?: string) =>
    getJson<OverviewResponse>("/api/v1/overview", cookie),
  automations: (cookie?: string) =>
    getJson<AutomationsResponse>("/api/v1/automations", cookie),
};
