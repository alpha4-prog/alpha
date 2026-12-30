"use client";

import { useEffect, type ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import { useAuth } from "@/lib/auth";
import type { Role } from "@/lib/types";

export function RequireRole({ role, children }: { role: Role; children: ReactNode }) {
  const { user, loading } = useAuth();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (loading) return;
    if (!user || user.role !== role) {
      const next = pathname && pathname !== "/" ? `&next=${encodeURIComponent(pathname)}` : "";
      router.replace(`/login?role=${role}${next}`);
    }
  }, [loading, user, role, router, pathname]);

  if (loading || !user || user.role !== role) {
    return (
      <div className="page-loading">
        <span className="spinner" aria-hidden="true" />
        <p>Checking your access…</p>
      </div>
    );
  }

  return <>{children}</>;
}
