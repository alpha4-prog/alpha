import type { Metadata } from "next";
import { RequireRole } from "@/components/RequireRole";
import { AdminRepayments } from "@/components/AdminRepayments";

export const metadata: Metadata = { title: "Repayments tracking" };

export default function AdminRepaymentsPage() {
  return (
    <RequireRole role="admin">
      <div className="admin-page">
        <AdminRepayments />
      </div>
    </RequireRole>
  );
}
