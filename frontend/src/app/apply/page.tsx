import type { Metadata } from "next";
import { Suspense } from "react";
import { ApplyFlow } from "@/components/ApplyFlow";

export const metadata: Metadata = {
  title: "Apply for a tool",
  description: "Three-step Kora onboarding: your details, six-month MoMo cashflow and one guarantor.",
};

export default function ApplyPage() {
  return (
    <Suspense
      fallback={
        <div className="page-loading">
          <span className="spinner" /> Loading application…
        </div>
      }
    >
      <ApplyFlow />
    </Suspense>
  );
}
