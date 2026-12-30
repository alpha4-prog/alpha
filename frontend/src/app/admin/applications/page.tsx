import type { Metadata } from "next";
import { RequireRole } from "@/components/RequireRole";
import { AdminApplications } from "@/components/AdminApplications";

export const metadata: Metadata = { title: "Applications review" };

export default function AdminApplicationsPage() {
  return (
    <RequireRole role="admin">
      <div className="admin-page">
        <AdminApplications />
      </div>
    </RequireRole>
  );
}
