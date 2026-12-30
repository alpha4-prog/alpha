import type { Metadata } from "next";
import { RequireRole } from "@/components/RequireRole";
import { AdminOverview } from "@/components/AdminOverview";

export const metadata: Metadata = { title: "Operations overview" };

export default function AdminOverviewPage() {
  return (
    <RequireRole role="admin">
      <div className="admin-page">
        <AdminOverview />
      </div>
    </RequireRole>
  );
}
