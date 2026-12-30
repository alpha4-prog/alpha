import type {
  AdminOverview,
  Application,
  Asset,
  Contract,
  Dashboard,
  DemoAccount,
  LockoutsResponse,
  LoginResponse,
  OverdueJobSummary,
  Payment,
  Quote,
  RepaymentsResponse,
  ScoreResult,
  User,
} from "./types";

const API_BASE = (process.env.NEXT_PUBLIC_API_URL ?? "/api").replace(/\/$/, "");
export const TOKEN_KEY = "kora_token";
export const USER_KEY = "kora_user";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

type RequestOptions = {
  method?: string;
  body?: unknown;
  auth?: boolean;
};

function readToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, auth = true } = options;
  const headers = new Headers({ Accept: "application/json" });
  if (auth) {
    const token = readToken();
    if (token) headers.set("Authorization", `Bearer ${token}`);
  }

  let payload: BodyInit | undefined;
  if (body instanceof FormData) {
    payload = body;
  } else if (body !== undefined) {
    headers.set("Content-Type", "application/json");
    payload = JSON.stringify(body);
  }

  let response: Response;
  try {
    response = await fetch(`${API_BASE}${path}`, { method, headers, body: payload, cache: "no-store" });
  } catch {
    throw new ApiError("Cannot reach the Kora server. Check your connection and try again.", 0);
  }

  if (!response.ok) {
    let message = `Request failed (${response.status}).`;
    try {
      const data = await response.json();
      if (typeof data?.detail === "string") message = data.detail;
      else if (Array.isArray(data?.detail)) {
        message = data.detail
          .map((item: { msg?: string; loc?: (string | number)[] }) => item.msg ?? JSON.stringify(item))
          .join(" ");
      }
    } catch {
      // Keep the default message.
    }
    throw new ApiError(message, response.status);
  }

  return (await response.json()) as T;
}

function query(params: Record<string, string | number | boolean | undefined | null>): string {
  const search = new URLSearchParams();
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") search.set(key, String(value));
  });
  const value = search.toString();
  return value ? `?${value}` : "";
}

export const api = {
  // Auth
  demoAccounts: () => request<{ accounts: DemoAccount[] }>("/auth/demo-accounts", { auth: false }),
  loginCustomer: (phone: string, pin: string) =>
    request<LoginResponse>("/auth/customer/login", { method: "POST", body: { phone, pin }, auth: false }),
  loginAdmin: (email: string, password: string) =>
    request<LoginResponse>("/auth/admin/login", { method: "POST", body: { email, password }, auth: false }),
  me: () => request<{ user: User }>("/auth/me"),

  // Catalog
  getAssets: (params: { category?: string; search?: string; featured?: boolean; digital?: boolean } = {}) =>
    request<{ assets: Asset[]; total: number }>(`/assets${query(params)}`, { auth: false }),
  getAsset: (key: string) => request<{ asset: Asset }>(`/assets/${encodeURIComponent(key)}`, { auth: false }),
  getQuote: (assetId: number, downPct: number, months: number, frequency: "daily" | "weekly") =>
    request<{ asset_id: number; asset_name: string; quote: Quote }>(
      `/assets/${assetId}/quote${query({ down_payment_pct: downPct, months, frequency })}`,
      { auth: false },
    ),

  // Scoring + application
  precheckCashflow: (payload: {
    asset_id: number;
    down_payment_pct: number;
    months: number;
    frequency: "daily" | "weekly";
    momo_avg_monthly_inflow: number;
    momo_low_month_inflow: number;
    momo_avg_monthly_outflow: number;
    momo_avg_transactions: number;
    momo_statement_months: number;
    applicant_phone?: string;
    guarantor?: { full_name: string; phone: string; relationship: string; consented: boolean };
  }) => request<ScoreResult>("/scoring/cashflow", { method: "POST", body: payload, auth: false }),
  verifyGuarantor: (payload: {
    full_name: string;
    phone: string;
    relationship: string;
    consented: boolean;
    applicant_phone?: string;
  }) => request<{ verified: boolean; checks: { key: string; label: string; passed: boolean }[]; message: string }>(
    "/scoring/guarantor/verify",
    { method: "POST", body: payload, auth: false },
  ),
  submitApplication: (formData: FormData) =>
    request<{ application: Application; access_token: string; token_type: string; user: User; next_step: string }>(
      "/applications",
      { method: "POST", body: formData },
    ),

  // Customer portal
  getDashboard: () => request<Dashboard>("/me/dashboard"),
  initiatePayment: (contractId: number, phone?: string) =>
    request<{ payment: Payment; message: string }>("/payments/initiate", {
      method: "POST",
      body: { contract_id: contractId, phone },
    }),
  simulatePayment: (paymentId: number, outcome: "success" | "fail") =>
    request<{ payment: Payment; contract: Contract }>(`/payments/${paymentId}/simulate`, {
      method: "POST",
      body: { outcome },
    }),
  getPayment: (paymentId: number) => request<{ payment: Payment }>(`/payments/${paymentId}`),

  // Admin
  adminGetOverview: () => request<AdminOverview>("/admin/overview"),
  adminGetApplications: (status = "all") =>
    request<{ applications: Application[]; counts: { all: number; submitted: number; approved: number; rejected: number } }>(
      `/admin/applications${query({ status })}`,
    ),
  adminDecideApplication: (applicationId: number, action: "approve" | "reject", note?: string) =>
    request<{ application: Application; contract: Contract | null }>(`/admin/applications/${applicationId}/decision`, {
      method: "POST",
      body: { action, note: note || null },
    }),
  adminGetRepayments: () => request<RepaymentsResponse>("/admin/repayments"),
  adminGetLockouts: () => request<LockoutsResponse>("/admin/lockouts"),
  adminLockoutAction: (contractId: number, action: "lock" | "unlock", reason?: string) =>
    request<{ contract: Contract; event: unknown; message: string }>(`/admin/contracts/${contractId}/lockout`, {
      method: "POST",
      body: { action, reason: reason || null },
    }),
  adminRunOverdueCheck: () =>
    request<{ summary: OverdueJobSummary; message: string }>("/admin/jobs/overdue-check", { method: "POST" }),
};
