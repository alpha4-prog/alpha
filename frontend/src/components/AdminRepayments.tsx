"use client";

import { Fragment, useCallback, useEffect, useState } from "react";
import {
  CalendarClock,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  CircleDollarSign,
  Clock,
  Info,
  LockKeyhole,
  Play,
  RefreshCw,
  ShieldCheck,
  Smartphone,
  TriangleAlert,
  X,
} from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { formatDate, formatDateTime, formatPhone, formatRelativeDue, formatRwf, initials } from "@/lib/formatters";
import type { Contract, OverdueJobSummary, RepaymentsResponse } from "@/lib/types";
import { StatusBadge } from "./StatusBadge";

function SummaryCard({
  icon,
  label,
  value,
  note,
  tone = "",
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
  note: string;
  tone?: string;
}) {
  return (
    <article className={`mini-stat ${tone}`}>
      <span className="mini-stat-icon">{icon}</span>
      <div>
        <span className="mini-stat-label">{label}</span>
        <strong>{value}</strong>
        <span className="mini-stat-note">{note}</span>
      </div>
    </article>
  );
}

function ExpandedContract({ contract }: { contract: Contract }) {
  const lastEvent = contract.lock_events?.[0];
  return (
    <div className="expand-grid">
      <div>
        <h4>Next installments</h4>
        {contract.status === "paid_off" ? (
          <p className="expand-note">
            All {contract.installment_count} installments are paid. Ownership transferred on {formatDate(contract.completed_at)}.
          </p>
        ) : (
          <ul className="expand-installments">
            {contract.next_installments.slice(0, 6).map((item) => (
              <li key={item.id}>
                <span className="expand-seq">{String(item.sequence).padStart(2, "0")}</span>
                <span>{formatDate(item.due_date)}</span>
                <span className={item.status === "overdue" ? "is-late" : ""}>{formatRelativeDue(item.due_date, item.days_until_due)}</span>
                <strong>{formatRwf(item.amount)}</strong>
              </li>
            ))}
          </ul>
        )}
        {contract.status !== "paid_off" && (
          <p className="expand-note">Showing the next {Math.min(6, contract.next_installments.length)} unpaid installments.</p>
        )}
      </div>
      <div>
        <h4>Contract terms</h4>
        <dl className="expand-terms">
          <div>
            <dt>Down payment</dt>
            <dd>{formatRwf(contract.down_payment)}</dd>
          </div>
          <div>
            <dt>Amount financed</dt>
            <dd>{formatRwf(contract.principal)}</dd>
          </div>
          <div>
            <dt>Service charge ({contract.markup_pct}%)</dt>
            <dd>{formatRwf(contract.markup_amount)}</dd>
          </div>
          <div>
            <dt>Total payable</dt>
            <dd>{formatRwf(contract.total_payable)}</dd>
          </div>
          <div>
            <dt>Total paid</dt>
            <dd>{formatRwf(contract.amount_paid)}</dd>
          </div>
          <div>
            <dt>Last payment</dt>
            <dd>{contract.last_payment_at ? formatDateTime(contract.last_payment_at) : "None yet"}</dd>
          </div>
        </dl>
      </div>
      <div>
        <h4>Protection</h4>
        {contract.asset.is_digital && contract.asset.mdm_enabled ? (
          <>
            <p className="expand-note">
              Remote lock is available. Device ID <code>{contract.device_identifier ?? "—"}</code>.
            </p>
            {lastEvent ? (
              <div className={`expand-event ${lastEvent.success ? "" : "is-failed"}`}>
                <span>
                  {lastEvent.action === "lock" ? <LockKeyhole size={14} /> : <ShieldCheck size={14} />}
                  Last event: {lastEvent.action === "lock" ? "Paused" : "Unlocked"} ({lastEvent.source})
                </span>
                <small>{formatDateTime(lastEvent.created_at)}</small>
                {lastEvent.reason && <p>{lastEvent.reason}</p>}
              </div>
            ) : (
              <p className="expand-note">No lockout events yet.</p>
            )}
          </>
        ) : (
          <p className="expand-note">
            Physical asset. No remote lock. Protected by the MoMo cashflow score, guarantor consent and community
            follow-up.
          </p>
        )}
      </div>
    </div>
  );
}

export function AdminRepayments() {
  const [data, setData] = useState<RepaymentsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [expandedId, setExpandedId] = useState<number | null>(null);
  const [jobResult, setJobResult] = useState<OverdueJobSummary | null>(null);
  const [jobBusy, setJobBusy] = useState(false);
  const [jobError, setJobError] = useState<string | null>(null);

  const load = useCallback(async (silent = false) => {
    if (silent) setRefreshing(true);
    else setLoading(true);
    setError(null);
    try {
      const res = await api.adminGetRepayments();
      setData(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load repayments.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  async function runDailyCheck() {
    if (jobBusy) return;
    setJobBusy(true);
    setJobError(null);
    try {
      const res = await api.adminRunOverdueCheck();
      setJobResult(res.summary);
      await load(true);
    } catch (err) {
      setJobError(err instanceof ApiError ? err.message : "The daily check could not run.");
    } finally {
      setJobBusy(false);
    }
  }

  if (loading) {
    return (
      <div className="container admin-container">
        <div className="page-loading">
          <span className="spinner" aria-hidden="true" />
          <p>Loading repayments…</p>
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="container admin-container">
        <div className="empty-state">
          <h2>Could not load repayments.</h2>
          <p>{error ?? "Something went wrong."}</p>
          <button className="btn btn-dark" type="button" onClick={() => void load()}>
            <RefreshCw size={16} /> Try again
          </button>
        </div>
      </div>
    );
  }

  const { summary, contracts } = data;

  return (
    <div className="container admin-container">
      <div className="admin-head">
        <div>
          <p className="eyebrow">Collections</p>
          <h1>
            Every installment, <em>in one view.</em>
          </h1>
          <p className="admin-head-lead">
            Track daily and weekly payments across the pilot. The daily check sends reminders, marks late installments and
            pauses digital devices after the grace period.
          </p>
        </div>
        <div className="admin-head-actions">
          {refreshing && (
            <span className="refresh-note">
              <RefreshCw size={14} className="spin" /> Updating…
            </span>
          )}
          <button className="btn btn-ghost btn-sm" type="button" onClick={() => void load(true)} disabled={jobBusy}>
            <RefreshCw size={15} /> Refresh
          </button>
          <button className="btn btn-primary btn-sm" type="button" onClick={() => void runDailyCheck()} disabled={jobBusy}>
            {jobBusy ? <RefreshCw size={15} className="spin" /> : <Play size={15} />}
            {jobBusy ? "Running check…" : "Run daily check"}
          </button>
        </div>
      </div>

      {jobError && (
        <div className="form-banner is-error" role="alert">
          <TriangleAlert size={17} />
          <span>{jobError}</span>
        </div>
      )}

      {jobResult && (
        <div className="job-result" role="status">
          <div className="job-result-head">
            <span className="job-result-icon">
              <CheckCircle2 size={19} />
            </span>
            <div>
              <strong>Daily check complete · {formatDate(jobResult.run_date)}</strong>
              <span>
                Checked {jobResult.checked_contracts} active contract{jobResult.checked_contracts === 1 ? "" : "s"}.
              </span>
            </div>
            <button type="button" className="icon-btn" onClick={() => setJobResult(null)} aria-label="Dismiss result">
              <X size={16} />
            </button>
          </div>
          <div className="job-result-stats">
            <span>
              <strong>{jobResult.reminders_sent}</strong> reminders logged
            </span>
            <span>
              <strong>{jobResult.overdue_marked}</strong> installments marked overdue
            </span>
            <span>
              <strong>{jobResult.locked}</strong> devices paused
            </span>
            <span>
              <strong>{jobResult.unlocked}</strong> devices unlocked
            </span>
          </div>
          {jobResult.errors.length > 0 && (
            <ul className="job-errors">
              {jobResult.errors.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          )}
        </div>
      )}

      <div className="mini-stat-grid">
        <SummaryCard
          icon={<CalendarClock size={19} />}
          label="Active plans"
          value={String(summary.active_contracts)}
          note={`${formatRwf(summary.outstanding_balance_rwf)} outstanding`}
        />
        <SummaryCard
          icon={<TriangleAlert size={19} />}
          label="Overdue plans"
          value={String(summary.overdue_contracts)}
          note={`${formatRwf(summary.payable_now_rwf)} payable now`}
          tone={summary.overdue_contracts > 0 ? "is-orange" : ""}
        />
        <SummaryCard
          icon={<Clock size={19} />}
          label="Due within 3 days"
          value={String(summary.due_soon_contracts)}
          note="Includes today's installments"
          tone={summary.due_soon_contracts > 0 ? "is-gold" : ""}
        />
        <SummaryCard
          icon={<LockKeyhole size={19} />}
          label="Devices paused"
          value={String(summary.locked_devices)}
          note="Unlocks when overdue clears"
          tone={summary.locked_devices > 0 ? "is-dark" : ""}
        />
        <SummaryCard
          icon={<CheckCircle2 size={19} />}
          label="Paid off"
          value={String(summary.completed_contracts)}
          note="Ownership transferred"
          tone="is-green"
        />
      </div>

      <section className="panel table-panel">
        <div className="panel-head">
          <div>
            <p className="eyebrow">Live book</p>
            <h3>Active and completed contracts</h3>
          </div>
          <span className="panel-meta">
            <CircleDollarSign size={15} /> {contracts.length} contract{contracts.length === 1 ? "" : "s"}
          </span>
        </div>

        {contracts.length === 0 ? (
          <div className="mini-empty">
            <CalendarClock size={22} />
            <p>No contracts yet. Approve an application to create the first payment plan.</p>
          </div>
        ) : (
          <div className="table-scroll">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Customer</th>
                  <th>Tool</th>
                  <th>Status</th>
                  <th>Progress</th>
                  <th>Next due</th>
                  <th>Installment</th>
                  <th>Payable now</th>
                  <th>Device</th>
                  <th aria-label="Details" />
                </tr>
              </thead>
              <tbody>
                {contracts.map((contract) => {
                  const expanded = expandedId === contract.id;
                  const digital = contract.asset.is_digital && contract.asset.mdm_enabled;
                  return (
                    <Fragment key={contract.id}>
                      <tr className={expanded ? "is-expanded" : ""}>
                        <td data-label="Customer">
                          <div className="table-person">
                            <span className="table-avatar">{initials(contract.customer?.full_name)}</span>
                            <div>
                              <strong>{contract.customer?.full_name}</strong>
                              <span>{formatPhone(contract.customer?.phone)}</span>
                            </div>
                          </div>
                        </td>
                        <td data-label="Tool">
                          <div className="table-tool">
                            <strong>{contract.asset.name}</strong>
                            <span>{contract.contract_ref}</span>
                          </div>
                        </td>
                        <td data-label="Status">
                          <StatusBadge status={contract.status} />
                        </td>
                        <td data-label="Progress">
                          <div className="table-progress">
                            <div className="progress">
                              <span style={{ width: `${Math.min(100, contract.progress_pct)}%` }} />
                            </div>
                            <span>
                              {contract.installments_paid}/{contract.installment_count}
                            </span>
                          </div>
                        </td>
                        <td data-label="Next due">
                          {contract.next_due_date ? (
                            <div className="table-stack">
                              <strong>{formatDate(contract.next_due_date)}</strong>
                              <span className={contract.overdue_days > 0 ? "is-late" : ""}>
                                {formatRelativeDue(contract.next_due_date, contract.next_payment?.days_until_due)}
                              </span>
                            </div>
                          ) : (
                            <span className="muted-small">All paid</span>
                          )}
                        </td>
                        <td data-label="Installment">
                          <div className="table-stack">
                            <strong>{formatRwf(contract.installment_amount)}</strong>
                            <span>/ {contract.frequency === "daily" ? "day" : "week"}</span>
                          </div>
                        </td>
                        <td data-label="Payable now">
                          {contract.payable_now > 0 ? (
                            <strong className={contract.overdue_days > 0 || contract.lock_status === "locked" ? "text-orange" : ""}>
                              {formatRwf(contract.payable_now)}
                            </strong>
                          ) : (
                            <span className="muted-small">—</span>
                          )}
                        </td>
                        <td data-label="Device">
                          {digital ? (
                            <span className={`lock-chip ${contract.lock_status === "locked" ? "is-locked" : ""}`}>
                              {contract.lock_status === "locked" ? (
                                <>
                                  <LockKeyhole size={13} /> Paused
                                </>
                              ) : (
                                <>
                                  <Smartphone size={13} /> Remote lock
                                </>
                              )}
                            </span>
                          ) : (
                            <span className="lock-chip is-physical">
                              <ShieldCheck size={13} /> No remote lock
                            </span>
                          )}
                        </td>
                        <td>
                          <button
                            type="button"
                            className="btn btn-ghost btn-sm table-view-btn"
                            onClick={() => setExpandedId(expanded ? null : contract.id)}
                            aria-expanded={expanded}
                          >
                            {expanded ? "Hide" : "View"}
                            {expanded ? <ChevronUp size={15} /> : <ChevronDown size={15} />}
                          </button>
                        </td>
                      </tr>
                      {expanded && (
                        <tr className="expand-row">
                          <td colSpan={9}>
                            <ExpandedContract contract={contract} />
                          </td>
                        </tr>
                      )}
                    </Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
        <p className="fine-print">
          <Info size={14} /> Production runs this check every day at 07:00 CAT. Running it more than once is safe:
          reminders are de-duplicated per customer, contract and day.
        </p>
      </section>
    </div>
  );
}
