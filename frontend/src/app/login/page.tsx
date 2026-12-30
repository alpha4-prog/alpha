import type { Metadata } from "next";
import { Suspense } from "react";
import { LoginForm } from "@/components/LoginForm";

export const metadata: Metadata = {
  title: "Sign in",
  description: "Sign in to your Kora customer dashboard or the Kora operations console.",
};

export default function LoginPage() {
  return (
    <Suspense
      fallback={
        <div className="page-loading">
          <span className="spinner" /> Loading sign in…
        </div>
      }
    >
      <LoginForm />
    </Suspense>
  );
}
