"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import {
  ArrowRight,
  BarChart3,
  Check,
  LoaderCircle,
  LockKeyhole,
  ShieldCheck,
  Smartphone,
  Sparkles,
  UserRound,
} from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { safeNextPath } from "@/lib/formatters";
import type { DemoAccount, Role } from "@/lib/types";

export function LoginForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { signIn } = useAuth();
  const requestedRole = searchParams.get("role") === "admin" ? "admin" : "customer";
  const nextParam = searchParams.get("next");

  const [role, setRole] = useState<Role>(requestedRole);
  const [phone, setPhone] = useState("");
  const [pin, setPin] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [demoAccounts, setDemoAccounts] = useState<DemoAccount[]>([]);
  const [busy, setBusy] = useState<"form" | "demo" | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    api
      .demoAccounts()
      .then((res) => {
        if (active) setDemoAccounts(res.accounts);
      })
      .catch(() => undefined);
    return () => {
      active = false;
    };
  }, []);

  const customerDemo = demoAccounts.find((account) => account.role === "customer");
  const adminDemo = demoAccounts.find((account) => account.role === "admin");

  function switchRole(nextRole: Role) {
    setRole(nextRole);
    setError(null);
  }

  function finishLogin(token: string, user: Parameters<typeof signIn>[1]) {
    signIn(token, user);
    const fallback = user.role === "admin" ? "/admin" : "/dashboard";
    router.replace(safeNextPath(nextParam, fallback));
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    if (busy) return;
    setError(null);
    setBusy("form");
    try {
      if (role === "customer") {
        const res = await api.loginCustomer(phone, pin);
        finishLogin(res.access_token, res.user);
      } else {
        const res = await api.loginAdmin(email, password);
        finishLogin(res.access_token, res.user);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not sign in. Check your details and try again.");
    } finally {
      setBusy(null);
    }
  }

  async function handleDemo(account: DemoAccount) {
    if (busy) return;
    setError(null);
    setBusy("demo");
    try {
      const res =
        account.role === "admin"
          ? await api.loginAdmin(account.email ?? "", account.password ?? "")
          : await api.loginCustomer(account.phone ?? "", account.pin ?? "");
      finishLogin(res.access_token, res.user);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Demo sign in failed. Is the backend running with demo data?");
    } finally {
      setBusy(null);
    }
  }

  return (
    <div className="login-page">
      <div className="container login-grid">
        <section className="login-panel">
          <p className="eyebrow eyebrow-light">Kora account</p>
          <h1>
            Welcome back.
            <br />
            <em>Your tools are waiting.</em>
          </h1>
          <p className="login-lead">
            Check your balance, pay your next installment with MoMo and watch your ownership grow.
          </p>
          <ul className="login-benefits">
            <li>
              <span>
                <Smartphone size={18} />
              </span>
              <div>
                <strong>Pay from your phone</strong>
                <p>Clear a weekly or daily installment in a few taps.</p>
              </div>
            </li>
            <li>
              <span>
                <LockKeyhole size={18} />
              </span>
              <div>
                <strong>Unlock instantly</strong>
                <p>If a digital device is paused, paying the overdue amount unlocks it.</p>
              </div>
            </li>
            <li>
              <span>
                <ShieldCheck size={18} />
              </span>
              <div>
                <strong>Own it at the end</strong>
                <p>Every cleared payment moves the tool closer to being yours.</p>
              </div>
            </li>
          </ul>
          <div className="login-quote">
            <p>&ldquo;The tool earns. The tool pays. Then the tool is mine.&rdquo;</p>
            <span>The Kora promise</span>
          </div>
        </section>

        <section className="login-card">
          <div className="login-tabs" role="tablist" aria-label="Account type">
            <button
              type="button"
              role="tab"
              aria-selected={role === "customer"}
              className={role === "customer" ? "is-active" : ""}
              onClick={() => switchRole("customer")}
            >
              <UserRound size={16} /> Customer
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={role === "admin"}
              className={role === "admin" ? "is-active" : ""}
              onClick={() => switchRole("admin")}
            >
              <BarChart3 size={16} /> Operations
            </button>
          </div>

          <h2>{role === "customer" ? "Sign in to your dashboard" : "Sign in to operations"}</h2>
          <p className="login-card-sub">
            {role === "customer"
              ? "Use the phone number and 4-digit PIN from your Kora application."
              : "For the Kora credit and collections team only."}
          </p>

          {error && (
            <div className="form-banner is-error" role="alert">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="login-form">
            {role === "customer" ? (
              <>
                <div className="field">
                  <label htmlFor="login-phone">Phone number</label>
                  <input
                    id="login-phone"
                    className="input"
                    value={phone}
                    onChange={(event) => setPhone(event.target.value)}
                    placeholder="0788 123 456"
                    inputMode="tel"
                    autoComplete="tel"
                    required
                  />
                </div>
                <div className="field">
                  <label htmlFor="login-pin">4-digit PIN</label>
                  <input
                    id="login-pin"
                    className="input"
                    type="password"
                    value={pin}
                    onChange={(event) => setPin(event.target.value.replace(/\D/g, "").slice(0, 4))}
                    placeholder="••••"
                    inputMode="numeric"
                    autoComplete="current-password"
                    maxLength={4}
                    required
                  />
                </div>
              </>
            ) : (
              <>
                <div className="field">
                  <label htmlFor="login-email">Work email</label>
                  <input
                    id="login-email"
                    className="input"
                    type="email"
                    value={email}
                    onChange={(event) => setEmail(event.target.value)}
                    placeholder="admin@kora.rw"
                    autoComplete="username"
                    required
                  />
                </div>
                <div className="field">
                  <label htmlFor="login-password">Password</label>
                  <input
                    id="login-password"
                    className="input"
                    type="password"
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                    placeholder="Your password"
                    autoComplete="current-password"
                    required
                  />
                </div>
              </>
            )}

            <button type="submit" className="btn btn-primary btn-lg btn-block" disabled={busy !== null}>
              {busy === "form" ? <LoaderCircle size={18} className="spin" /> : <ArrowRight size={18} />}
              {busy === "form" ? "Signing in…" : role === "customer" ? "Open my dashboard" : "Open operations"}
            </button>
          </form>

          {(customerDemo || adminDemo) && (
            <div className="demo-access">
              <div className="demo-access-head">
                <Sparkles size={15} />
                <strong>Demo access</strong>
                <span>One tap. No password needed.</span>
              </div>
              <div className="demo-access-buttons">
                {customerDemo && (
                  <button
                    type="button"
                    className="demo-account-btn"
                    onClick={() => handleDemo(customerDemo)}
                    disabled={busy !== null}
                  >
                    <span className="demo-avatar">A</span>
                    <span className="demo-account-copy">
                      <strong>{customerDemo.name} · Customer</strong>
                      <small>
                        {customerDemo.phone} · PIN {customerDemo.pin}
                      </small>
                    </span>
                    {busy === "demo" ? <LoaderCircle size={16} className="spin" /> : <ArrowRight size={16} />}
                  </button>
                )}
                {adminDemo && (
                  <button
                    type="button"
                    className="demo-account-btn"
                    onClick={() => handleDemo(adminDemo)}
                    disabled={busy !== null}
                  >
                    <span className="demo-avatar demo-avatar-admin">K</span>
                    <span className="demo-account-copy">
                      <strong>{adminDemo.name} · Admin</strong>
                      <small>
                        {adminDemo.email} · {adminDemo.password}
                      </small>
                    </span>
                    {busy === "demo" ? <LoaderCircle size={16} className="spin" /> : <ArrowRight size={16} />}
                  </button>
                )}
              </div>
              <p className="demo-access-foot">
                <Check size={13} /> More demo customers: Jean · 0788654321 (locked phone) · Claudine · 0722334455
                (paid off) · PIN 1234.
              </p>
            </div>
          )}

          <p className="login-foot">
            New to Kora? <Link href="/apply">Apply for a tool</Link> instead.
          </p>
        </section>
      </div>
    </div>
  );
}
