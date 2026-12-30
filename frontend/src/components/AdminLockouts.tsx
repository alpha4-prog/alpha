"use client";

import { useCallback, useEffect, useState } from "react";
import {
  CheckCircle2,
  Clock,
  History,
  Info,
  LoaderCircle,
  LockKeyhole,
  RefreshCw,
  ShieldCheck,
  Smartphone,
  Unlock,
  XCircle,
} from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { formatDate, formatDateTime, formatRelativeDue, formatRwf } from "@/lib/formatters";
import type { Contract, LockoutsResponse } from "@/lib/types";
import { Modal } from "./Modal";
import { StatusBadge } from "./StatusBadge";

type PendingAction = { contract: Contract; action: "lock" | "unlock" };

function sourceLabel(source: string): string {
  if (source === "auto") return "Auto job";
  if (source === "payment") return "MoMo payment";
  if (source === "manual") return "Manual";
  if (source === "system") return "System";
  return source;
}

export function AdminLockouts() {
  const [data, setData] = useState<LockoutsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const [flash, setFlash] = useState<string | null>(null);
  const [pending, setPending] = useState<PendingAction | null>(null);
  const [reason, setReason] = useState("");
  const [modalError, setModalError] = useState<string | null>(null);
  const [actionBusy, setActionBusy] = useState(false);

  const load = useCallback(async (silent = false) => {
    if (silent) setRefreshing(true);
    else setLoading(true);
    setError(null);
    try {
      const res = await api.adminGetLockouts();
      setData(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load lockout controls.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  function openAction(contract: Contract, action: "lock" | "unlock") {
    setPending({ contract, action });
    setReason("");
    setModalError(null);
    setFlash(null);
  }

  function closeModal() {
    if (actionBusy) return;
    setPending(null);
    setReason("");
    setModalError(null);
  }

  async function confirmAction() {
    if (!pending || actionBusy) return;
    setActionBusy(true);
    setModalError(null);
    try {
      const res = await api.adminLockoutAction(pending.contract.id, pending.action, reason.trim() || undefined);
      setFlash(
        `${pending.contract.customer?.full_name ?? "Customer"} · ${pending.contract.asset.name}: ${res.message}`,
      );
      setPending(null);
      setReason("");
      await load(true);
    } catch (err) {
      setModalError(err instanceof ApiError ? err.message : "The device command failed. Nothing changed.");
    } finally {
      setActionBusy(false);
    }
  }

  if (loading) {
    return (
      <div className="container admin-container">
        <div className="page-loading">
          <span className="spinner" aria-hidden="true" />
          <p>Loading device controls…</p>
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="container admin-container">
        <div className="empty-state">
          <h2>Could not load lockout controls.</h2>
          <p>{error ?? "Something went wrong."}</p>
          <button className="btn btn-dark" type="button" onClick={() => void load()}>
            <RefreshCw size={16} /> Try again
          </button>
        </div>
      </div>
    );
  }

  const { summary, contracts, events } = data;

  return (
    <div className="container admin-container">
      <div className="admin-head">
        <div>
          <p className="eyebrow">Device protection</p>
          <h1>
            Pause late devices. <em>Unlock on payment.</em>
          </h1>
          <p className="admin-head-lead">
            Remote lock works on smartphones, tablets and e-motos with MDM enabled. A device pauses after{" "}
            {summary.grace_days} days overdue and unlocks as soon as the overdue amount clears on MoMo.
          </p>
        </div>
        <div className="admin-head-actions">
          {refreshing && (
            <span className="refresh-note">
              <RefreshCw size={14} className="spin" /> Updating…
            </span>
          )}
          <button className="btn btn-ghost btn-sm" type="button" onClick={() => void load(true)}>
            <RefreshCw size={15} /> Refresh
          </button>
        </div>
      </div>

      {flash && (
        <div className="form-banner is-success" role="status">
          <CheckCircle2 size={17} />
          <span>{flash}</span>
        </div>
      )}

      <div className="lock-policy">
        <div className="lock-policy-head">
          <ShieldCheck size={18} />
          <strong>How the lockout engine works</strong>
        </div>
        <div className="policy-steps">
          <span>
            <i>1</i> Reminder 24h before due
          </span>
          <span>
            <i>2</i> Overdue notices
          </span>
          <span>
            <i>3</i> Device pauses after {summary.grace_days} days
          </span>
          <span className="is-good">
            <i>4</i> MoMo payment unlocks instantly
          </span>
        </div>
      </div>

      <div className="mini-stat-grid lock-stats">
        <article className="mini-stat">
          <span className="mini-stat-icon">
            <Smartphone size={19} />
          </span>
          <div>
            <span className="mini-stat-label">Digital contracts</span>
            <strong>{summary.digital_contracts}</strong>
            <span className="mini-stat-note">With remote lock enabled</span>
          </div>
        </article>
        <article className={`mini-stat ${summary.locked > 0 ? "is-orange" : ""}`}>
          <span className="mini-stat-icon">
            <LockKeyhole size={19} />
          </span>
          <div>
            <span className="mini-stat-label">Paused now</span>
            <strong>{summary.locked}</strong>
            <span className="mini-stat-note">Waiting for a MoMo payment</span>
          </div>
        </article>
        <article className="mini-stat is-green">
          <span className="mini-stat-icon">
            <Unlock size={19} />
          </span>
          <div>
            <span className="mini-stat-label">Active devices</span>
            <strong>{summary.unlocked}</strong>
            <span className="mini-stat-note">Unlocked and in use</span>
          </div>
        </article>
        <article className="mini-stat">
          <span className="mini-stat-icon">
            <Clock size={19} />
          </span>
          <div>
            <span className="mini-stat-label">Grace period</span>
            <strong>{summary.grace_days} days</strong>
            <span className="mini-stat-note">{summary.overdue} digital contract{summary.overdue === 1 ? "" : "s"} overdue</span>
          </div>
        </article>
      </div>

      <div className="lockout-grid">
        {contracts.length === 0 && (
          <div className="panel mini-empty">
            <Smartphone size={24} />
            <p>No digital contracts yet. Smartphones, tablets and e-motos will appear here when financed.</p>
          </div>
        )}
        {contracts.map((contract) => {
          const locked = contract.lock_status === "locked";
          const paidOff = contract.status === "paid_off";
          return (
            <article className={`lockout-card ${locked ? "is-paused" : ""}`} key={contract.id}>
              <div className="lockout-top">
                <img src={contract.asset.image_url} alt={contract.asset.name} />
                <div className="lockout-title">
                  <span className="lockout-customer">{contract.customer?.full_name}</span>
                  <h3>{contract.asset.name}</h3>
                  <p>{contract.contract_ref}</p>
                </div>
                <StatusBadge status={contract.status} />
              </div>

              <div className={`lockout-state ${locked ? "is-locked" : paidOff ? "is-done" : "is-active"}`}>
                <span className="lockout-state-icon">
                  {locked ? <LockKeyhole size={21} /> : paidOff ? <CheckCircle2 size={21} /> : <Unlock size={21} />}
                </span>
                <div>
                  <strong>{paidOff ? "Contract complete" : locked ? "Device paused" : "Device active"}</strong>
                  <span>
                    {paidOff
                      ? `Ownership transferred ${formatDate(contract.completed_at)}. No lock controls apply.`
                      : locked
                        ? `Paused ${contract.locked_at ? formatDateTime(contract.locked_at) : ""} · ${contract.overdue_days} day(s) overdue`
                        : contract.overdue_days > 0
                          ? `${contract.overdue_days} day(s) overdue · inside the ${summary.grace_days}-day grace period`
                          : "Payments in good standing. No lock scheduled."}
                  </span>
                </div>
              </div>

              <dl className="lockout-facts">
                <div>
                  <dt>Device ID</dt>
                  <dd className="mono">{contract.device_identifier ?? "—"}</dd>
                </div>
                <div>
                  <dt>Overdue amount</dt>
                  <dd className={contract.overdue_amount > 0 ? "text-orange" : ""}>{formatRwf(contract.overdue_amount)}</dd>
                </div>
                <div>
                  <dt>Payable now</dt>
                  <dd>{formatRwf(contract.payable_now)}</dd>
                </div>
                <div>
                  <dt>Next due</dt>
                  <dd>
                    {contract.next_due_date
                      ? `${formatDate(contract.next_due_date)} · ${formatRelativeDue(contract.next_due_date, contract.next_payment?.days_until_due)}`
                      : "All paid"}
                  </dd>
                </div>
              </dl>

              <div className="lockout-actions">
                {paidOff ? (
                  <span className="lockout-done">
                    <CheckCircle2 size={16} /> Ownership transferred
                  </span>
                ) : locked ? (
                  <button type="button" className="btn btn-primary" onClick={() => openAction(contract, "unlock")}>
                    <Unlock size={16} /> Unlock device
                  </button>
                ) : (
                  <button type="button" className="btn btn-danger-outline" onClick={() => openAction(contract, "lock")}>
                    <LockKeyhole size={16} /> Pause device
                  </button>
                )}
                {!paidOff && (
                  <span className="lockout-hint">
                    {locked ? "Unlocking does not clear the overdue balance." : "Manual pause takes effect immediately."}
                  </span>
                )}
              </div>
            </article>
          );
        })}
      </div>

      <div className="physical-note">
        <ShieldCheck size={19} />
        <p>
          <strong>Physical tools have no remote lock.</strong> Blenders, freezers, sewing machines and solar kits are
          protected by the six-month MoMo cashflow score, guarantor consent, community follow-up and Kora&apos;s title
          until the final installment.
        </p>
      </div>

      <section className="panel events-panel">
        <div className="panel-head">
          <div>
            <p className="eyebrow">Audit trail</p>
            <h3>Recent lockout events</h3>
          </div>
          <span className="panel-meta">
            <History size={15} /> Latest {events.length}
          </span>
        </div>
        {events.length === 0 ? (
          <div className="mini-empty">
            <History size={22} />
            <p>No lockout events yet. Automatic locks and unlocks will be logged here.</p>
          </div>
        ) : (
          <ul className="event-list">
            {events.map((event) => (
              <li key={event.id} className={event.success ? "" : "is-failed"}>
                <span className={`event-icon ${event.action === "lock" ? "is-lock" : "is-unlock"} ${event.success ? "" : "is-fail"}`}>
                  {event.action === "lock" ? <LockKeyhole size={16} /> : <Unlock size={16} />}
                </span>
                <div className="event-copy">
                  <strong>
                    {event.action === "lock" ? "Paused" : "Unlocked"} · {event.contract_ref ?? `Contract ${event.contract_id}`}
                    {event.customer_name ? ` · ${event.customer_name}` : ""}
                  </strong>
                  <span>{event.reason ?? "No reason recorded."}</span>
                </div>
                <div className="event-side">
                  <span className={`source-pill source-${event.source}`}>{sourceLabel(event.source)}</span>
                  <span className="event-time">{formatDateTime(event.created_at)}</span>
                  {!event.success && (
                    <span className="event-failed">
                      <XCircle size={13} /> Failed
                    </span>
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      <Modal
        open={!!pending}
        onClose={closeModal}
        eyebrow="Device control"
        title={pending?.action === "lock" ? "Pause this device?" : "Unlock this device?"}
        width="520px"
      >
        {pending && (
          <div className="lockout-modal">
            <div className="lockout-modal-target">
              <img src={pending.contract.asset.image_url} alt={pending.contract.asset.name} />
              <div>
                <strong>
                  {pending.contract.customer?.full_name} · {pending.contract.asset.name}
                </strong>
                <span>{pending.contract.contract_ref}</span>
                <code>{pending.contract.device_identifier}</code>
              </div>
            </div>

            {modalError && (
              <div className="form-banner is-error" role="alert">
                <XCircle size={17} />
                <span>{modalError}</span>
              </div>
            )}

            {pending.action === "lock" ? (
              <p className="lockout-modal-copy">
                The device will pause immediately and the customer will not be able to use it until it is unlocked. In
                the demo, paying the overdue amount on MoMo unlocks it again. This action is logged with your name.
              </p>
            ) : (
              <p className="lockout-modal-copy">
                The device will unlock immediately.
                {pending.contract.overdue_amount > 0
                  ? ` This contract still has ${formatRwf(pending.contract.overdue_amount)} overdue, so the next daily check may pause it again.`
                  : " This account has no overdue balance."}
              </p>
            )}

            <div className="field">
              <label htmlFor="lockout-reason">Reason (optional, saved to the audit log)</label>
              <input
                id="lockout-reason"
                className="input"
                value={reason}
                onChange={(event) => setReason(event.target.value)}
                placeholder={pending.action === "lock" ? "e.g. Manual pause for field follow-up" : "e.g. Paid in cash at the office"}
                maxLength={240}
              />
            </div>

            <div className="pay-actions">
              <button type="button" className="btn btn-primary btn-lg" onClick={() => void confirmAction()} disabled={actionBusy}>
                {actionBusy ? (
                  <LoaderCircle size={18} className="spin" />
                ) : pending.action === "lock" ? (
                  <LockKeyhole size={18} />
                ) : (
                  <Unlock size={18} />
                )}
                {actionBusy ? "Sending command…" : pending.action === "lock" ? "Pause device" : "Unlock device"}
              </button>
              <button type="button" className="btn btn-ghost" onClick={closeModal} disabled={actionBusy}>
                Cancel
              </button>
            </div>
            <p className="fine-print">
              <Info size={14} /> Manual actions override the automatic schedule for this moment only. The daily check
              applies the {summary.grace_days}-day grace rule again.
            </p>
          </div>
        )}
      </Modal>
    </div>
  );
}
