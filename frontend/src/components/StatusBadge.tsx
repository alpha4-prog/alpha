import { Check, LockKeyhole, TriangleAlert } from "lucide-react";
import { CONTRACT_STATUS_LABELS } from "@/lib/quote";

type Tone = "green" | "gold" | "orange" | "red" | "dark" | "muted";

const TONES: Record<string, Tone> = {
  active: "green",
  approved: "green",
  successful: "green",
  paid: "green",
  paid_off: "green",
  due_soon: "gold",
  submitted: "gold",
  pending: "gold",
  due: "gold",
  scheduled: "muted",
  overdue: "orange",
  locked: "red",
  rejected: "muted",
  failed: "red",
};

export function StatusBadge({
  status,
  label,
  size = "md",
  className = "",
}: {
  status: string;
  label?: string;
  size?: "sm" | "md";
  className?: string;
}) {
  const tone = TONES[status] ?? "muted";
  const text = label ?? CONTRACT_STATUS_LABELS[status] ?? status;
  return (
    <span className={`status-badge status-${tone} status-${size} ${className}`}>
      {status === "locked" ? (
        <LockKeyhole size={size === "sm" ? 11 : 13} strokeWidth={2.6} />
      ) : status === "overdue" ? (
        <TriangleAlert size={size === "sm" ? 11 : 13} strokeWidth={2.6} />
      ) : status === "paid_off" || status === "paid" || status === "approved" ? (
        <Check size={size === "sm" ? 11 : 13} strokeWidth={2.8} />
      ) : (
        <span className="status-dot" />
      )}
      {text}
    </span>
  );
}
