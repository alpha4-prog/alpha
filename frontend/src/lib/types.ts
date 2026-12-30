export type Role = "customer" | "admin";

export interface User {
  id: number;
  role: Role;
  full_name: string;
  phone: string | null;
  email: string | null;
  national_id: string | null;
  occupation: string | null;
  business_location: string | null;
  monthly_income: number | null;
  created_at: string | null;
}

export interface AssetBrief {
  id: number;
  name: string;
  slug: string;
  category: string;
  image_url: string;
  cash_price: number;
  is_digital: boolean;
  mdm_enabled: boolean;
}

export interface Asset extends AssetBrief {
  tagline: string;
  description: string;
  units_in_stock: number;
  in_stock: boolean;
  income_use: string;
  income_lift_rwf: number;
  featured: boolean;
  default_down_pct: number;
  min_down_pct: number;
  max_down_pct: number;
  default_term_months: number;
  terms: number[];
  markup_6m: number;
  markup_9m: number;
  markup_12m: number;
  from_daily: number;
  from_weekly: number;
  distributor: { id: number; name: string; location: string; commission_pct?: number } | null;
}

export interface Quote {
  cash_price: number;
  down_payment_pct: number;
  down_payment: number;
  financed_amount: number;
  markup_pct: number;
  markup_amount: number;
  total_payable: number;
  total_cost: number;
  installment_count: number;
  installment_amount: number;
  last_installment_amount: number;
  monthly_equivalent: number;
  frequency: "daily" | "weekly";
  months: number;
  payments_per_month: number;
  term_label: string;
}

export interface ScoreFactor {
  key: string;
  label: string;
  points: number;
  max_points: number;
  detail: string;
}

export interface GuarantorCheck {
  key: string;
  label: string;
  passed: boolean;
}

export interface GuarantorVerification {
  verified: boolean;
  normalized_phone: string | null;
  checks: GuarantorCheck[];
  method?: string;
  message: string;
}

export interface ScoreResult {
  score: number;
  risk_band: "low" | "medium" | "high" | "very_high" | string;
  recommendation: "approve" | "review" | "decline" | string;
  summary: string;
  affordability_ratio: number;
  affordability_pct: number;
  factors: ScoreFactor[];
  quote?: Quote;
  guarantor_verification?: GuarantorVerification;
}

export type ContractStatus = "active" | "due_soon" | "overdue" | "locked" | "paid_off";
export type InstallmentStatus = "scheduled" | "due" | "overdue" | "paid";

export interface InstallmentItem {
  id: number;
  sequence: number;
  due_date: string;
  amount: number;
  amount_paid: number;
  amount_due: number;
  status: InstallmentStatus;
  days_until_due: number;
  paid_at: string | null;
}

export interface LockoutEvent {
  id: number;
  contract_id: number;
  contract_ref?: string | null;
  customer_name?: string | null;
  action: "lock" | "unlock" | string;
  source: string;
  reason: string | null;
  success: boolean;
  provider_ref: string | null;
  created_at: string;
}

export interface Contract {
  id: number;
  contract_ref: string;
  status: ContractStatus;
  lock_status: "not_applicable" | "unlocked" | "locked";
  device_identifier: string | null;
  locked_at: string | null;
  completed_at: string | null;
  asset: AssetBrief;
  customer?: User;
  principal: number;
  down_payment: number;
  markup_pct: number;
  markup_amount: number;
  total_payable: number;
  installment_count: number;
  installments_paid: number;
  installment_amount: number;
  last_installment_amount: number;
  frequency: "daily" | "weekly";
  term_months: number;
  start_date: string;
  end_date: string;
  next_due_date: string | null;
  amount_paid: number;
  balance_remaining: number;
  progress_pct: number;
  overdue_days: number;
  overdue_amount: number;
  next_payment: (InstallmentItem & { amount_due: number }) | null;
  payable_now: number;
  pay_now_covers: number;
  next_installments: InstallmentItem[];
  last_payment_at: string | null;
  created_at: string;
  schedule?: InstallmentItem[];
  lock_events?: LockoutEvent[];
}

export interface Guarantor {
  full_name: string;
  phone: string;
  relationship: string;
  consented: boolean;
}

export interface Application {
  id: number;
  application_ref: string;
  status: "submitted" | "approved" | "rejected";
  asset: AssetBrief;
  asset_full?: Asset;
  customer?: User;
  down_payment_pct: number;
  term_months: number;
  frequency: "daily" | "weekly";
  cash_price: number;
  down_payment: number;
  financed_amount: number;
  markup_pct: number;
  markup_amount: number;
  total_payable: number;
  installment_count: number;
  installment_amount: number;
  last_installment_amount: number;
  monthly_equivalent: number;
  momo_avg_monthly_inflow: number;
  momo_low_month_inflow: number;
  momo_avg_monthly_outflow: number;
  momo_avg_transactions: number;
  momo_statement_months: number;
  score: number;
  risk_band: string;
  score_factors: { summary?: string; factors?: ScoreFactor[] } | ScoreFactor[];
  recommendation: string;
  affordability_ratio: number;
  affordability_pct: number;
  decision_note: string | null;
  decided_at: string | null;
  id_document_url: string | null;
  momo_statement_url: string | null;
  guarantor: Guarantor | null;
  contract_id: number | null;
  contract_ref: string | null;
  created_at: string;
}

export interface PaymentAllocation {
  installment_id: number;
  sequence: number | null;
  amount: number;
}

export interface Payment {
  id: number;
  payment_ref: string;
  contract_id: number;
  amount: number;
  currency: string;
  phone: string;
  provider: string;
  provider_ref: string | null;
  status: "pending" | "successful" | "failed";
  simulated: boolean;
  failure_reason: string | null;
  initiated_at: string;
  completed_at: string | null;
  allocations: PaymentAllocation[];
}

export interface DashboardSummary {
  active_contracts: number;
  completed_contracts: number;
  total_balance: number;
  overdue_amount: number;
  payable_now: number;
  next_due_date: string | null;
}

export interface Dashboard {
  user: User;
  summary: DashboardSummary;
  primary_contract: Contract | null;
  contracts: Contract[];
  completed_contracts: Contract[];
  latest_application: Application | null;
  applications: Application[];
  recent_payments: Payment[];
}

export interface PilotOverview {
  pilot_pool_rwf: number;
  deployed_rwf: number;
  available_rwf: number;
  outstanding_balance_rwf: number;
  collected_total_rwf: number;
  collected_this_month_rwf: number;
  on_time_rate_pct: number;
  active_contracts: number;
  completed_contracts: number;
  overdue_contracts: number;
  due_soon_contracts: number;
  locked_devices: number;
  pending_applications: number;
  approved_applications: number;
  rejected_applications: number;
  avg_ticket_rwf: number;
  installments_due_to_date: number;
  installments_paid_on_time: number;
}

export interface AdminOverview {
  pilot: PilotOverview;
  application_counts: { all: number; submitted: number; approved: number; rejected: number };
  collections_by_month: { key: string; label: string; amount: number }[];
}

export interface RepaymentsResponse {
  contracts: Contract[];
  summary: {
    active_contracts: number;
    overdue_contracts: number;
    locked_devices: number;
    due_soon_contracts: number;
    completed_contracts: number;
    outstanding_balance_rwf: number;
    payable_now_rwf: number;
  };
}

export interface LockoutsResponse {
  contracts: Contract[];
  events: LockoutEvent[];
  summary: {
    digital_contracts: number;
    locked: number;
    unlocked: number;
    overdue: number;
    grace_days: number;
  };
}

export interface DemoAccount {
  role: Role;
  label: string;
  name: string;
  phone?: string;
  pin?: string;
  email?: string;
  password?: string;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface OverdueJobSummary {
  run_date: string;
  checked_contracts: number;
  reminders_sent: number;
  overdue_marked: number;
  locked: number;
  unlocked: number;
  errors: string[];
}
