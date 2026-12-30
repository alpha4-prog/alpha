"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  ArrowRight,
  ArrowUpRight,
  CalendarClock,
  CheckCircle2,
  Clock,
  FileClock,
  History,
  LockKeyhole,
  PartyPopper,
  ReceiptText,
  RefreshCw,
  ShieldCheck,
  Wallet,
} from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { formatDate, formatDateTime, formatRelativeDue, formatRwf, firstName } from "@/lib/formatters";
import type { Contract, Dashboard, InstallmentItem, Payment } from "@/lib/types";
import { MoMoPayButton } from "./MoMoPayButton";
import { StatusBadge } from "./StatusBadge";

function installmentHint(item: InstallmentItem): string {
  if (item.status === "paid") return "Paid";
  return formatRelativeDue(item.due_date, item.days_until_due);
}

function InstallmentRow({ item }: { item: InstallmentItem }) {
  const late = item.status === "overdue";
  const due = item.status === "due";
  return (
    <li className={`installment-row ${late ? "is-overdue" : ""} ${due ? "is-due" : ""}`}>
      <span className="installment-seq">{String(item.sequence).padStart(2, "0")}</span>
      <div className="installment-copy">
        <strong>{formatDate(item.due_date)}</strong>
        <span>{installmentHint(item)}</span>
      </div>
      <StatusBadge status={item.status} size="sm" />
      <span className="installment-amount">{formatRwf(item.amount)}</span>
    </li>
  );
}

function PaymentRow({ payment }: { payment: Payment }) {
  const sequences = payment.allocations.map((item) => `#${item.sequence}`).join(", ");
  const icon =
    payment.status === "successful" ? (
      <CheckCircle2 size={18} />
    ) : payment.status === "pending" ? (
      <Clock size={18} />
    ) : (
      <RefreshCw size={17} />
    );
  return (
    <li className="payment-row">
      <span className={`payment-icon is-${payment.status}`}>{icon}</span>
      <div className="payment-copy">
        <strong>{formatRwf(payment.amount)}</strong>
        <span>
          {formatDateTime(payment.completed_at ?? payment.initiated_at)}
          {sequences ? ` · Installment ${sequences}` : ""}
        </span>
      </div>
      <div className="payment-side">
        <StatusBadge status={payment.status} size="sm" />
        <span className="payment-ref">{payment.payment_ref}</span>
      </div>
    </li>
  );
}

function OwnedToolCard({ contract }: { contract: Contract }) {
  return (
    <article className="owned-card">
      <div className="owned-media">
        <img src={contract.asset.image_url} alt={contract.asset.name} />
      </div>
      <div className="owned-copy">
        <StatusBadge status="paid_off" size="sm" />
        <h3>{contract.asset.name}</h3>
        <p>
          {contract.installment_count} installments cleared · {formatDate(contract.completed_at)} · {contract.contract_ref}
        </p>
      </div>
      <CheckCircle2 size={22} className="owned-check" />
    </article>
  );
}

export function CustomerDashboard() {
  const [data, setData] = useState<Dashboard | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (silent = false) => {
    if (silent) setRefreshing(true);
    else setLoading(true);
    setError(null);
    try {
      const res = await api.getDashboard();
      setData(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load your dashboard.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function handlePaid() {
    await load(true);
  }

  if (loading) {
    return (
      <div className="page dashboard-page">
        <div className="container page-loading">
          <span className="spinner" aria-hidden="true" />
          <p>Loading your dashboard…</p>
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="page dashboard-page">
        <div className="container narrow">
          <div className="empty-state">
            <h2>We could not load your dashboard.</h2>
            <p>{error ?? "Something went wrong. Try again."}</p>
            <button className="btn btn-dark" type="button" onClick={() => void load()}>
              <RefreshCw size={16} /> Try again
            </button>
          </div>
        </div>
      </div>
    );
  }

  const contract = data.primary_contract;
  const pendingApplication =
    data.latest_application?.status === "submitted"
      ? data.latest_application
      : data.applications.find((item) => item.status === "submitted") ?? null;
  const firstNameValue = firstName(data.user.full_name);
  const todayLabel = formatDate(new Date().toISOString(), "rw", { weekday: true });
  const owned = data.completed_contracts;
  const showOwnedSection = owned.length > 0 && contract?.status !== "paid_off";
  const hasAnything = !!contract || !!pendingApplication || owned.length > 0;

  return (
    <div className="page dashboard-page">
      <div className="container">
        <div className="dash-head">
          <div>
            <p className="eyebrow">
              Muraho, {firstNameValue} · {todayLabel}
            </p>
            <h1>
              Your work. <em>Your progress.</em>
            </h1>
          </div>
          <div className="dash-head-actions">
            {refreshing && (
              <span className="refresh-note">
                <RefreshCw size={14} className="spin" /> Updating…
              </span>
            )}
            <button type="button" className="btn btn-ghost btn-sm" onClick={() => void load(true)}>
              <RefreshCw size={15} /> Refresh
            </button>
            <Link href="/catalog" className="btn btn-dark btn-sm">
              Browse tools <ArrowUpRight size={15} />
            </Link>
          </div>
        </div>

        {pendingApplication && (
          <section className="pending-card">
            <span className="pending-icon">
              <FileClock size={24} />
            </span>
            <div className="pending-copy">
              <span className="eyebrow">Application under review</span>
              <h3>{pendingApplication.asset_full?.name ?? pendingApplication.asset.name}</h3>
              <p>
                {pendingApplication.application_ref} · submitted {formatDate(pendingApplication.created_at)} ·{" "}
                {formatRwf(pendingApplication.installment_amount)} / {pendingApplication.frequency === "daily" ? "day" : "week"}
              </p>
            </div>
            <div className="pending-side">
              <StatusBadge status="submitted" />
              <span>Score {pendingApplication.score}/850</span>
            </div>
          </section>
        )}

        {contract && (
          <>
            <section className={`dash-hero ${contract.status === "locked" ? "is-locked" : ""}`}>
              <div className="dash-hero-main">
                <div className="dash-hero-top">
                  <StatusBadge status={contract.status} />
                  <span className="dash-ref">
                    <ReceiptText size={14} /> {contract.contract_ref}
                  </span>
                </div>
                <div className="dash-tool-row">
                  <div className="dash-tool-thumb">
                    <img src={contract.asset.image_url} alt={contract.asset.name} />
                  </div>
                  <div>
                    <h2>{contract.asset.name}</h2>
                    <p>
                      {contract.asset.is_digital && contract.asset.mdm_enabled
                        ? "Remote-lock protected"
                        : "Guarantor-backed"}{" "}
                      · {contract.term_months}-month plan · {contract.frequency} payments
                    </p>
                  </div>
                </div>

                <div className="dash-balance">
                  <span>Balance remaining</span>
                  <strong>{formatRwf(contract.balance_remaining)}</strong>
                  <span className="dash-balance-sub">of {formatRwf(contract.total_payable)} in installments</span>
                </div>
                <div className="progress progress-light">
                  <span style={{ width: `${Math.min(100, contract.progress_pct)}%` }} />
                </div>
                <div className="dash-progress-meta">
                  <span>
                    {contract.installments_paid} of {contract.installment_count} payments made
                  </span>
                  <span>{contract.progress_pct.toFixed(0)}% paid</span>
                </div>

                <div className="dash-mini-stats">
                  <div>
                    <span>Paid so far</span>
                    <strong>{formatRwf(contract.amount_paid)}</strong>
                  </div>
                  <div>
                    <span>Installment</span>
                    <strong>
                      {formatRwf(contract.installment_amount)} / {contract.frequency === "daily" ? "day" : "week"}
                    </strong>
                  </div>
                  <div>
                    <span>Title transfers</span>
                    <strong>{formatDate(contract.end_date)}</strong>
                  </div>
                </div>
              </div>

              <div className="dash-pay-card">
                {contract.status === "paid_off" ? (
                  <div className="paid-off-panel">
                    <span className="paid-off-icon">
                      <PartyPopper size={26} />
                    </span>
                    <h3>This tool is yours.</h3>
                    <p>
                      The final installment cleared on {formatDate(contract.completed_at)}. Ownership has transferred to
                      you.
                    </p>
                    <Link href="/catalog" className="btn btn-primary">
                      Finance another tool <ArrowRight size={16} />
                    </Link>
                  </div>
                ) : (
                  <>
                    {contract.status === "locked" && (
                      <div className="lock-alert">
                        <LockKeyhole size={19} />
                        <p>
                          <strong>Device paused.</strong> Clear {formatRwf(contract.overdue_amount)} to unlock your{" "}
                          {contract.asset.name} immediately.
                        </p>
                      </div>
                    )}
                    {contract.status === "overdue" && contract.lock_status !== "locked" && (
                      <div className="lock-alert is-soft">
                        <CalendarClock size={19} />
                        <p>
                          <strong>{contract.overdue_days} day(s) late.</strong> Clear {formatRwf(contract.overdue_amount)} to
                          bring your account back in good standing.
                        </p>
                      </div>
                    )}
                    <span className="pay-card-label">
                      {contract.status === "overdue" || contract.status === "locked" ? "Overdue now" : "Next payment"}
                    </span>
                    <div className="pay-card-amount">
                      <strong>{formatRwf(contract.payable_now)}</strong>
                    </div>
                    <p className="pay-card-due">
                      {contract.pay_now_covers > 1
                        ? `Covers ${contract.pay_now_covers} unpaid installments`
                        : contract.next_payment
                          ? `Installment ${contract.next_payment.sequence} of ${contract.installment_count}`
                          : ""}
                      {contract.next_due_date
                        ? ` · ${formatRelativeDue(contract.next_due_date, contract.next_payment?.days_until_due)} (${formatDate(contract.next_due_date)})`
                        : ""}
                    </p>
                    <MoMoPayButton contract={contract} onPaid={handlePaid} />
                    <p className="pay-card-hint">
                      {contract.asset.is_digital && contract.asset.mdm_enabled ? (
                        <>
                          <LockKeyhole size={14} /> Paying clears overdue installments and unlocks your device.
                        </>
                      ) : (
                        <>
                          <ShieldCheck size={14} /> No hidden fees. Your installment is fixed from day one.
                        </>
                      )}
                    </p>
                  </>
                )}
              </div>
            </section>

            <div className="dash-grid">
              <section className="panel schedule-panel">
                <div className="panel-head">
                  <div>
                    <p className="eyebrow">Payment plan</p>
                    <h3>Upcoming installments</h3>
                  </div>
                  <span className="panel-meta">
                    <CalendarClock size={15} /> {contract.installments_paid} paid · {contract.installment_count - contract.installments_paid} left
                  </span>
                </div>
                {contract.status === "paid_off" ? (
                  <div className="all-paid">
                    <CheckCircle2 size={22} /> All {contract.installment_count} installments are paid. Nothing more is due.
                  </div>
                ) : (
                  <>
                    <ol className="installment-list">
                      {contract.next_installments.map((item) => (
                        <InstallmentRow key={item.id} item={item} />
                      ))}
                    </ol>
                    <p className="fine-print">
                      Showing the next {contract.next_installments.length} unpaid installments.
                      {contract.frequency === "daily" ? " Daily plans collect Monday to Saturday." : " Weekly plans collect every 7 days."}
                    </p>
                  </>
                )}
              </section>

              <section className="panel payments-panel">
                <div className="panel-head">
                  <div>
                    <p className="eyebrow">Activity</p>
                    <h3>Recent payments</h3>
                  </div>
                  <span className="panel-meta">
                    <History size={15} /> Latest {data.recent_payments.length}
                  </span>
                </div>
                {data.recent_payments.length === 0 ? (
                  <div className="mini-empty">
                    <Wallet size={22} />
                    <p>No payments yet. Your first MoMo payment will show up here.</p>
                  </div>
                ) : (
                  <ul className="payment-list">
                    {data.recent_payments.slice(0, 6).map((payment) => (
                      <PaymentRow key={payment.id} payment={payment} />
                    ))}
                  </ul>
                )}
              </section>
            </div>
          </>
        )}

        {showOwnedSection && (
          <section className="owned-section">
            <div className="panel-head">
              <div>
                <p className="eyebrow">Paid off</p>
                <h3>Tools you own</h3>
              </div>
            </div>
            <div className="owned-grid">
              {owned.map((item) => (
                <OwnedToolCard key={item.id} contract={item} />
              ))}
            </div>
          </section>
        )}

        {!hasAnything && (
          <div className="empty-state dash-empty">
            <span className="empty-icon">
              <Wallet size={26} />
            </span>
            <h2>You do not have a tool plan yet.</h2>
            <p>Browse the pilot catalogue, pick a tool and apply in three steps. No land title needed.</p>
            <Link href="/catalog" className="btn btn-primary btn-lg">
              Browse tools <ArrowRight size={17} />
            </Link>
          </div>
        )}

        <p className="dash-footnote">
          <ShieldCheck size={15} /> Kora keeps title to each tool until the final installment is paid. Need help? WhatsApp{" "}
          <a href="tel:+250788000000">0788 000 000</a>.
        </p>
      </div>
    </div>
  );
}
