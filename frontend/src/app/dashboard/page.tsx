import type { Metadata } from "next";
import { RequireRole } from "@/components/RequireRole";
import { CustomerDashboard } from "@/components/CustomerDashboard";

export const metadata: Metadata = {
  title: "My dashboard",
  description: "Track your Kora balance, next due date and MoMo payments.",
};

export default function DashboardPage() {
  return (
    <RequireRole role="customer">
      <CustomerDashboard />
    </RequireRole>
  );
}
