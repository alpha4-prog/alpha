"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  BadgeCheck,
  Building2,
  CalendarDays,
  Check,
  CheckCircle2,
  FileText,
  Landmark,
  LoaderCircle,
  MapPin,
  Phone,
  RefreshCw,
  ShieldCheck,
  UserRound,
  X,
  XCircle,
} from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { formatDate, formatDateTime, formatPhone, formatRwf, initials } from "@/lib/formatters";
import type { Application, ScoreFactor } from "@/lib/types";
import { ScoreGauge } from "./ScoreGauge";
import { StatusBadge } from "./StatusBadge";

type Filter = "all" | "submitted" | "approved" | "rejected";

const FILTERS: { value: Filter; label: string; key: "all" | "submitted" | "approved" | "rejected" }[] = [
  { value: "all", label: "All", key: "all" },
  { value: "submitted", label: "Under review", key: "submitted" },
  { value: "approved", label: "Approved", key: "approved" },
  { value: "rejected", label: "Declined", key: "rejected" },
];

function factorsOf(application: Application): ScoreFactor[] {
  if (Array.isArray(application.score_factors)) return application.score_factors;
  return application.score_factors?.factors ?? [];
}

function summaryOf(application: Application): string {
  if (Array.isArray(application.score_factors)) return "";
  return application.score_factors?.summary ?? "";
}

function recLabel(rec: string): string {
  if (rec === "approve") return "Recommend approve";
  if (rec === "review") return "Manual review";
  return "Recommend decline";
}

export function AdminApplications() {
  const [applications, setApplications] = useState<Application[]>([]);
  const [counts, setCounts] = useState({ all: 0, submitted: 0, approved: 0, rejected: 0 });
  const [filter, setFilter] = useState<Filter>("all");
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [note, setNote] = useState("");
  const [decisionBusy, setDecisionBusy] = useState<"approve" | "reject" | null>(null);
  const [decisionError, setDecisionError] = useState<string | null>(null);
  const [flash, setFlash] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);
  const detailRef = useRef<HTMLDivElement>(null);

  const load = useCallback(async (silent = false) => {
    if (silent) setRefreshing(true);
    else setLoading(true);
    setError(null);
    try {
      const res = await api.adminGetApplications("all");
      setApplications(res.applications);
      setCounts(res.counts);
      setSelectedId((current) => {
        if (current && res.applications.some((item) => item.id === current)) return current;
        return res.applications[0]?.id ?? null;
      });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load applications.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    setDecisionError(null);
  }, [selectedId]);

  const visible = useMemo(
    () => (filter === "all" ? applications : applications.filter((item) => item.status === filter)),
    [applications, filter],
  );
  const selected = useMemo(
    () => applications.find((item) => item.id === selectedId) ?? null,
    [applications, selectedId],
  );

  function pick(application: Application) {
    setSelectedId(application.id);
    setNote(application.status === "submitted" ? "" : application.decision_note ?? "");
    setDecisionError(null);
    setFlash(null);
    if (typeof window !== "undefined" && window.innerWidth < 1024) {
      window.setTimeout(() => detailRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 60);
    }
  }

  async function decide(action: "approve" | "reject") {
    if (!selected || decisionBusy) return;
    setDecisionBusy(action);
    setDecisionError(null);
    setFlash(null);
    try {
      const res = await api.adminDecideApplication(selected.id, action, note.trim() || undefined);
      if (action === "approve" && res.contract) {
        setFlash(
          `Approved. Contract ${res.contract.contract_ref} created with ${res.contract.installment_count} ${
            res.contract.frequency
          } payments of ${formatRwf(res.contract.installment_amount)}. First payment due ${formatDate(res.contract.next_due_date)}.`,
        );
      } else {
        setFlash("Application declined. No contract was created.");
      }
      setNote("");
      await load(true);
    } catch (err) {
      setDecisionError(err instanceof ApiError ? err.message : "The decision could not be saved.");
    } finally {
      setDecisionBusy(null);
    }
  }

  if (loading) {
    return (
      <div className="container admin-container">
        <div className="page-loading">
          <span className="spinner" aria-hidden="true" />
          <p>Loading applications…</p>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="container admin-container">
        <div className="empty-state">
          <h2>Could not load applications.</h2>
          <p>{error}</p>
          <button className="btn btn-dark" type="button" onClick={() => void load()}>
            <RefreshCw size={16} /> Try again
          </button>
        </div>
      </div>
    );
  }

  const factors = selected ? factorsOf(selected) : [];
  const summary = selected ? summaryOf(selected) : "";

  return (
    <div className="container admin-container">
      <div className="admin-head">
        <div>
          <p className="eyebrow">Credit decisions</p>
          <h1>
            Applications, <em>with the full story.</em>
          </h1>
          <p className="admin-head-lead">
            Read the MoMo cashflow, the score and the guarantor before you decide. Approving creates the hire-purchase
            contract and installment schedule immediately.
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

      <div className="filter-tabs" role="tablist" aria-label="Filter applications">
        {FILTERS.map((item) => (
          <button
            key={item.value}
            type="button"
            role="tab"
            aria-selected={filter === item.value}
            className={`filter-tab ${filter === item.value ? "is-active" : ""}`}
            onClick={() => setFilter(item.value)}
          >
            {item.label}
            <span>{counts[item.key]}</span>
          </button>
        ))}
      </div>

      <div className="apps-layout">
        <div className="apps-list" aria-label="Applications">
          {visible.length === 0 && (
            <div className="mini-empty panel">
              <FileText size={22} />
              <p>No applications in this view.</p>
            </div>
          )}
          {visible.map((application) => {
            const isSelected = application.id === selectedId;
            return (
              <button
                key={application.id}
                type="button"
                className={`app-list-item ${isSelected ? "is-selected" : ""}`}
                onClick={() => pick(application)}
                aria-pressed={isSelected}
              >
                <span className="app-avatar">{initials(application.customer?.full_name)}</span>
                <span className="app-list-copy">
                  <span className="app-list-top">
                    <strong>{application.customer?.full_name ?? "Applicant"}</strong>
                    <StatusBadge status={application.status} size="sm" />
                  </span>
                  <span className="app-list-asset">{application.asset.name}</span>
                  <span className="app-list-meta">
                    {application.application_ref} · {formatDate(application.created_at)}
                  </span>
                </span>
                <span className="app-list-score">
                  <strong>{application.score}</strong>
                  <small>/850</small>
                  <span className={`rec-dot rec-${application.recommendation}`} title={recLabel(application.recommendation)} />
                </span>
              </button>
            );
          })}
        </div>

        <div className="app-detail" ref={detailRef}>
          {!selected ? (
            <div className="panel mini-empty">
              <UserRound size={24} />
              <p>Select an application to review it.</p>
            </div>
          ) : (
            <>
              {flash && (
                <div className="form-banner is-success" role="status">
                  <CheckCircle2 size={17} />
                  <span>{flash}</span>
                </div>
              )}
              {decisionError && (
                <div className="form-banner is-error" role="alert">
                  <XCircle size={17} />
                  <span>{decisionError}</span>
                </div>
              )}

              <section className="panel app-detail-card">
                <div className="app-detail-head">
                  <div className="app-detail-person">
                    <span className="app-avatar app-avatar-lg">{initials(selected.customer?.full_name)}</span>
                    <div>
                      <div className="app-detail-title">
                        <h2>{selected.customer?.full_name}</h2>
                        <StatusBadge status={selected.status} />
                      </div>
                      <p>
                        {selected.application_ref} · applied {formatDateTime(selected.created_at)}
                      </p>
                    </div>
                  </div>
                  <div className="app-detail-score">
                    <ScoreGauge score={selected.score} riskBand={selected.risk_band} size={124} label="Score" />
                    <span className={`rec-pill rec-${selected.recommendation}`}>{recLabel(selected.recommendation)}</span>
                  </div>
                </div>

                <div className="app-facts">
                  <span>
                    <Phone size={14} /> {formatPhone(selected.customer?.phone)}
                  </span>
                  <span>
                    <MapPin size={14} /> {selected.customer?.business_location}
                  </span>
                  <span>
                    <Building2 size={14} /> {selected.customer?.occupation}
                  </span>
                  <span>
                    <CalendarDays size={14} /> Income {formatRwf(selected.customer?.monthly_income ?? 0)} / month
                  </span>
                </div>

                <div className="app-asset-strip">
                  <img src={selected.asset.image_url} alt={selected.asset.name} />
                  <div>
                    <span className="eyebrow">Tool requested</span>
                    <h3>{selected.asset_full?.name ?? selected.asset.name}</h3>
                    <p>
                      {formatRwf(selected.cash_price)} cash price · {selected.down_payment_pct}% down ·{" "}
                      {selected.term_months} months · {selected.frequency}
                    </p>
                  </div>
                  <div className="app-asset-installment">
                    <strong>{formatRwf(selected.installment_amount)}</strong>
                    <span>/ {selected.frequency === "daily" ? "day" : "week"}</span>
                    <small>{selected.installment_count} payments</small>
                  </div>
                </div>

                <div className="app-terms-grid">
                  <div>
                    <span>Down payment</span>
                    <strong>{formatRwf(selected.down_payment)}</strong>
                  </div>
                  <div>
                    <span>Amount financed</span>
                    <strong>{formatRwf(selected.financed_amount)}</strong>
                  </div>
                  <div>
                    <span>Flat service charge ({selected.markup_pct}%)</span>
                    <strong>{formatRwf(selected.markup_amount)}</strong>
                  </div>
                  <div>
                    <span>Total in installments</span>
                    <strong>{formatRwf(selected.total_payable)}</strong>
                  </div>
                  <div>
                    <span>Final payment</span>
                    <strong>{formatRwf(selected.last_installment_amount)}</strong>
                  </div>
                  <div>
                    <span>Monthly equivalent</span>
                    <strong>{formatRwf(selected.monthly_equivalent)}</strong>
                  </div>
                </div>
              </section>

              <div className="app-detail-two">
                <section className="panel">
                  <div className="panel-head">
                    <div>
                      <p className="eyebrow">Cashflow check</p>
                      <h3>Six-month MoMo picture</h3>
                    </div>
                    <span className={`rec-pill rec-${selected.recommendation}`}>{selected.recommendation}</span>
                  </div>
                  <div className="momo-grid">
                    <div>
                      <span>Average money in</span>
                      <strong>{formatRwf(selected.momo_avg_monthly_inflow)}</strong>
                    </div>
                    <div>
                      <span>Slowest month in</span>
                      <strong>{formatRwf(selected.momo_low_month_inflow)}</strong>
                    </div>
                    <div>
                      <span>Average money out</span>
                      <strong>{formatRwf(selected.momo_avg_monthly_outflow)}</strong>
                    </div>
                    <div>
                      <span>Payments / month</span>
                      <strong>{selected.momo_avg_transactions}</strong>
                    </div>
                    <div>
                      <span>Statement history</span>
                      <strong>{selected.momo_statement_months} months</strong>
                    </div>
                    <div>
                      <span>Installment vs inflow</span>
                      <strong>{selected.affordability_pct.toFixed(1)}%</strong>
                    </div>
                  </div>
                  {summary && <p className="app-summary-note">{summary}</p>}
                  <div className="factor-list">
                    {factors.map((factor) => (
                      <div className="factor-row" key={factor.key} title={factor.detail}>
                        <div className="factor-head">
                          <span>{factor.label}</span>
                          <strong>
                            {factor.points}/{factor.max_points}
                          </strong>
                        </div>
                        <div className="factor-bar">
                          <span style={{ width: `${(factor.points / factor.max_points) * 100}%` }} />
                        </div>
                        <p className="factor-detail">{factor.detail}</p>
                      </div>
                    ))}
                  </div>
                </section>

                <div className="app-detail-side">
                  <section className="panel">
                    <div className="panel-head">
                      <div>
                        <p className="eyebrow">Guarantor</p>
                        <h3>{selected.guarantor?.full_name ?? "No guarantor"}</h3>
                      </div>
                      {selected.guarantor?.consented ? (
                        <span className="check-pill">
                          <Check size={13} /> Consent recorded
                        </span>
                      ) : (
                        <span className="warn-pill">No consent</span>
                      )}
                    </div>
                    {selected.guarantor && (
                      <div className="guarantor-lines">
                        <span>
                          <Phone size={14} /> {formatPhone(selected.guarantor.phone)}
                        </span>
                        <span>
                          <UserRound size={14} /> {selected.guarantor.relationship}
                        </span>
                      </div>
                    )}
                  </section>

                  <section className="panel">
                    <div className="panel-head">
                      <div>
                        <p className="eyebrow">Documents</p>
                        <h3>Uploaded files</h3>
                      </div>
                      <Landmark size={18} />
                    </div>
                    <div className="doc-links">
                      {selected.id_document_url ? (
                        <a href={selected.id_document_url} target="_blank" rel="noreferrer">
                          <FileText size={16} /> National ID upload
                        </a>
                      ) : (
                        <span className="doc-missing">National ID upload not provided</span>
                      )}
                      {selected.momo_statement_url ? (
                        <a href={selected.momo_statement_url} target="_blank" rel="noreferrer">
                          <FileText size={16} /> MoMo statement upload
                        </a>
                      ) : (
                        <span className="doc-missing">MoMo statement upload not provided (numbers entered manually)</span>
                      )}
                    </div>
                  </section>

                  <section className="panel decision-panel">
                    {selected.status === "submitted" ? (
                      <>
                        <div className="panel-head">
                          <div>
                            <p className="eyebrow">Your decision</p>
                            <h3>Approve or decline</h3>
                          </div>
                          <ShieldCheck size={19} />
                        </div>
                        <div className="field">
                          <label htmlFor="decision-note">Decision note (optional)</label>
                          <textarea
                            id="decision-note"
                            className="input textarea"
                            rows={3}
                            value={note}
                            onChange={(event) => setNote(event.target.value)}
                            placeholder="e.g. Strong juice bar cashflow. Approved under pilot rule."
                          />
                        </div>
                        <div className="decision-actions">
                          <button
                            type="button"
                            className="btn btn-primary"
                            onClick={() => void decide("approve")}
                            disabled={decisionBusy !== null}
                          >
                            {decisionBusy === "approve" ? <LoaderCircle size={17} className="spin" /> : <BadgeCheck size={17} />}
                            Approve & create contract
                          </button>
                          <button
                            type="button"
                            className="btn btn-danger-ghost"
                            onClick={() => void decide("reject")}
                            disabled={decisionBusy !== null}
                          >
                            {decisionBusy === "reject" ? <LoaderCircle size={17} className="spin" /> : <X size={17} />}
                            Decline
                          </button>
                        </div>
                        <p className="fine-print">
                          Approving reduces stock by one and creates the contract with the first installment due on the
                          next collection day. Check the recommendation above before deciding.
                        </p>
                      </>
                    ) : (
                      <div className="decision-done">
                        <div className="panel-head">
                          <div>
                            <p className="eyebrow">Decision recorded</p>
                            <h3>{selected.status === "approved" ? "Approved" : "Declined"}</h3>
                          </div>
                          <StatusBadge status={selected.status} />
                        </div>
                        <p className="decision-note-text">{selected.decision_note ?? "No note was added."}</p>
                        <p className="fine-print">
                          {formatDateTime(selected.decided_at)}
                          {selected.contract_ref ? ` · Contract ${selected.contract_ref}` : ""}
                        </p>
                      </div>
                    )}
                  </section>
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}
