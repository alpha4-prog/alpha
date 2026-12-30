import type { Metadata } from "next";
import { RequireRole } from "@/components/RequireRole";
import { AdminLockouts } from "@/components/AdminLockouts";

export const metadata: Metadata = { title: "Device lockouts" };

export default function AdminLockoutsPage() {
  return (
    <RequireRole role="admin">
      <div className="admin-page">
        <AdminLockouts />
      </div>
    </RequireRole>
  );
}
