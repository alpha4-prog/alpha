import type { Asset, Quote } from "./types";

export const CATEGORIES = [
  { value: "all", label: "All tools" },
  { value: "digital", label: "Digital" },
  { value: "mobility", label: "Mobility" },
  { value: "food", label: "Food & drink" },
  { value: "tailoring", label: "Tailoring" },
  { value: "energy", label: "Energy" },
];

export const CATEGORY_LABELS: Record<string, string> = {
  digital: "Digital",
  mobility: "Mobility",
  food: "Food & drink",
  tailoring: "Tailoring",
  energy: "Energy",
};

export const CONTRACT_STATUS_LABELS: Record<string, string> = {
  active: "Active",
  due_soon: "Due soon",
  overdue: "Overdue",
  locked: "Locked",
  paid_off: "Paid off",
  submitted: "Under review",
  approved: "Approved",
  rejected: "Declined",
  pending: "Pending",
  successful: "Paid",
  failed: "Failed",
  scheduled: "Scheduled",
  due: "Due today",
  paid: "Paid",
};

export function markupFor(asset: Asset, months: number): number {
  if (months === 6) return asset.markup_6m;
  if (months === 9) return asset.markup_9m;
  return asset.markup_12m;
}

/**
 * Mirrors backend/app/services/schedule_service.py calculate_quote().
 * Keep both in sync if pricing rules change.
 */
export function computeQuote(
  asset: Asset,
  downPaymentPct: number,
  months: number,
  frequency: "daily" | "weekly",
): Quote {
  const downPct = Math.round(downPaymentPct * 100) / 100;
  const markupPct = markupFor(asset, months);
  const downPayment = Math.round((asset.cash_price * downPct) / 100 / 100) * 100;
  const financedAmount = asset.cash_price - downPayment;
  const markupAmount = Math.round((financedAmount * markupPct) / 100);
  const totalPayable = financedAmount + markupAmount;
  const paymentsPerMonth = frequency === "daily" ? 26 : 4;
  const installmentCount = months * paymentsPerMonth;
  const installmentAmount = Math.floor(totalPayable / installmentCount);
  const lastInstallmentAmount = totalPayable - installmentAmount * (installmentCount - 1);

  return {
    cash_price: asset.cash_price,
    down_payment_pct: downPct,
    down_payment: downPayment,
    financed_amount: financedAmount,
    markup_pct: markupPct,
    markup_amount: markupAmount,
    total_payable: totalPayable,
    total_cost: downPayment + totalPayable,
    installment_count: installmentCount,
    installment_amount: installmentAmount,
    last_installment_amount: lastInstallmentAmount,
    monthly_equivalent: Math.ceil(totalPayable / months),
    frequency,
    months,
    payments_per_month: paymentsPerMonth,
    term_label: `${installmentCount} ${frequency === "daily" ? "daily" : "weekly"} payments over ${months} months`,
  };
}

export function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}
