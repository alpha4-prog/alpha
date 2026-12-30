"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import {
  ArrowRight,
  ArrowUpRight,
  CalendarClock,
  CircleDollarSign,
  FileCheck2,
  LockKeyhole,
  RefreshCw,
  ShieldAlert,
  Target,
  TriangleAlert,
  Wallet,
} from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { formatRwf, formatRwfCompact } from "@/lib/formatters";
import type { AdminOverview as AdminOverviewData } from "@/lib/types";

function OverviewSkeleton() {
  return (
    <div className="admin-skeleton">
      <div className="skeleton-line shimmer" style={{ width: "34%", height: 26 }} />
      <div className="kpi-grid">
        {[0, 1, 2, 3].map((item) => (
          <div className="kpi-card" key={item}>
            <div className="skeleton-line shimmer" style={{ width: "48%" }} />
            <div className="skeleton-line shimmer" style={{ width: "72%", height: 38 }} />
            <div className="skeleton-line shimmer" style={{ width: "88%" }} />
          </div>
        ))}
      </div>
    </div>
  );
}

export function AdminOverview() {
  const [data, setData] = useState<AdminOverviewData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [refreshing, setRefreshing] = useState(false);

  const load = useCallback(async (silent = false) => {
    if (silent) setRefreshing(true);
    else setLoading(true);
    setError(null);
    try {
      const res = await api.adminGetOverview();
      setData(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load the operations overview.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) {
    return (
      <div className="container admin-container">
        <OverviewSkeleton />
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="container admin-container">
        <div className="empty-state">
          <h2>Could not load the overview.</h2>
          <p>{error ?? "Something went wrong."}</p>
          <button className="btn btn-dark" type="button" onClick={() => void load()}>
            <RefreshCw size={16} /> Try again
          </button>
        </div>
      </div>
    );
  }

  const { pilot, collections_by_month, application_counts } = data;
  const maxCollection = Math.max(1, ...collections_by_month.map((month) => month.amount));
  const poolPct = pilot.pilot_pool_rwf > 0 ? Math.min(100, (pilot.deployed_rwf / pilot.pilot_pool_rwf) * 100) : 0;
  const targetContracts = 5;
  const totalContracts = pilot.active_contracts + pilot.completed_contracts;
  const onTimeGood = pilot.on_time_rate_pct >= 90;

  return (
    <div className="container admin-container">
      <div className="admin-head">
        <div>
          <p className="eyebrow">Pilot control room</p>
          <h1>
            The pilot, <em>at a glance.</em>
          </h1>
          <p className="admin-head-lead">
            Kigali · {totalContracts} financed assets · {pilot.active_contracts} active plans · target on-time repayment
            above 90%.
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
          <Link href="/admin/applications" className="btn btn-primary btn-sm">
            Review applications ({application_counts.submitted}) <ArrowRight size={15} />
          </Link>
        </div>
      </div>

      <div className="kpi-grid">
        <article className={`kpi-card kpi-feature ${onTimeGood ? "is-good" : "is-warn"}`}>
          <div className="kpi-top">
            <span className="kpi-label">
              <Target size={15} /> On-time repayment
            </span>
            <span className={`kpi-pill ${onTimeGood ? "is-good" : "is-warn"}`}>
              {onTimeGood ? "Above target" : "Below target"}
            </span>
          </div>
          <div className="kpi-value">{pilot.on_time_rate_pct.toFixed(1)}%</div>
          <div className="progress">
            <span style={{ width: `${Math.min(100, pilot.on_time_rate_pct)}%` }} />
            <i className="target-marker" style={{ left: "90%" }} title="90% target" />
          </div>
          <p className="kpi-note">
            {pilot.installments_paid_on_time} of {pilot.installments_due_to_date} due installments paid on time · target
            &gt;90%
          </p>
        </article>

        <article className="kpi-card">
          <div className="kpi-top">
            <span className="kpi-label">
              <Wallet size={15} /> Pilot pool deployed
            </span>
            <span className="kpi-pill">RWF 3M pool</span>
          </div>
          <div className="kpi-value">{formatRwfCompact(pilot.deployed_rwf)}</div>
          <div className="progress">
            <span style={{ width: `${poolPct}%` }} />
          </div>
          <p className="kpi-note">
            {poolPct.toFixed(0)}% of {formatRwf(pilot.pilot_pool_rwf)} deployed · {formatRwf(pilot.available_rwf)} available
          </p>
        </article>

        <article className="kpi-card">
          <div className="kpi-top">
            <span className="kpi-label">
              <CircleDollarSign size={15} /> Outstanding balance
            </span>
            <span className="kpi-pill">Receivables</span>
          </div>
          <div className="kpi-value">{formatRwfCompact(pilot.outstanding_balance_rwf)}</div>
          <p className="kpi-note">
            {pilot.active_contracts} active · {pilot.completed_contracts} paid off · average ticket{" "}
            {formatRwfCompact(pilot.avg_ticket_rwf)}
          </p>
        </article>

        <article className="kpi-card">
          <div className="kpi-top">
            <span className="kpi-label">
              <FileCheck2 size={15} /> Collected this month
            </span>
            <span className="kpi-pill">Lifetime {formatRwfCompact(pilot.collected_total_rwf)}</span>
          </div>
          <div className="kpi-value">{formatRwfCompact(pilot.collected_this_month_rwf)}</div>
          <p className="kpi-note">Successful MoMo collections since the 1st of this month.</p>
        </article>
      </div>

      <div className="admin-two-col">
        <section className="panel chart-panel">
          <div className="panel-head">
            <div>
              <p className="eyebrow">Collections</p>
              <h3>Last six months</h3>
            </div>
            <span className="panel-meta">RWF collected</span>
          </div>
          <div className="bar-chart" role="img" aria-label="Monthly collections for the last six months">
            {collections_by_month.map((month) => {
              const height = Math.max(4, (month.amount / maxCollection) * 100);
              const current = month.key === collections_by_month[collections_by_month.length - 1]?.key;
              return (
                <div className="bar-col" key={month.key} title={`${month.label}: ${formatRwf(month.amount)}`}>
                  <span className="bar-value">{month.amount > 0 ? formatRwfCompact(month.amount).replace("RWF ", "") : "—"}</span>
                  <div className="bar-track">
                    <div className={`bar-fill ${current ? "is-current" : ""}`} style={{ height: `${height}%` }} />
                  </div>
                  <span className="bar-label">{month.label}</span>
                </div>
              );
            })}
          </div>
          <p className="fine-print">
            Cash collections on successful payments, grouped by the month the payment completed (Kigali time).
          </p>
        </section>

        <section className="panel attention-panel">
          <div className="panel-head">
            <div>
              <p className="eyebrow">Needs attention</p>
              <h3>Today&apos;s follow-ups</h3>
            </div>
          </div>
          <div className="attention-list">
            <Link href="/admin/applications" className={`attention-item ${application_counts.submitted > 0 ? "is-active" : ""}`}>
              <span className="attention-icon is-gold">
                <FileCheck2 size={19} />
              </span>
              <div>
                <strong>{application_counts.submitted} application{application_counts.submitted === 1 ? "" : "s"} to review</strong>
                <span>{application_counts.approved} approved · {application_counts.rejected} declined so far</span>
              </div>
              <ArrowUpRight size={17} />
            </Link>
            <Link href="/admin/repayments" className={`attention-item ${pilot.overdue_contracts > 0 ? "is-danger" : ""}`}>
              <span className="attention-icon is-orange">
                <TriangleAlert size={19} />
              </span>
              <div>
                <strong>{pilot.overdue_contracts} overdue contract{pilot.overdue_contracts === 1 ? "" : "s"}</strong>
                <span>{pilot.due_soon_contracts} due within 3 days · {formatRwfCompact(pilot.outstanding_balance_rwf)} outstanding</span>
              </div>
              <ArrowUpRight size={17} />
            </Link>
            <Link href="/admin/lockouts" className={`attention-item ${pilot.locked_devices > 0 ? "is-danger" : ""}`}>
              <span className="attention-icon is-dark">
                <LockKeyhole size={19} />
              </span>
              <div>
                <strong>{pilot.locked_devices} device{pilot.locked_devices === 1 ? "" : "s"} paused</strong>
                <span>Unlocks automatically when the overdue amount clears on MoMo</span>
              </div>
              <ArrowUpRight size={17} />
            </Link>
            <div className="attention-item is-static">
              <span className="attention-icon is-green">
                <ShieldAlert size={19} />
              </span>
              <div>
                <strong>{totalContracts} of {targetContracts} pilot assets financed</strong>
                <span>Pilot goal: 5–10 assets from the RWF 3M pool</span>
              </div>
              <span className="attention-check">{totalContracts >= targetContracts ? "On track" : `${totalContracts}/${targetContracts}`}</span>
            </div>
          </div>
        </section>
      </div>

      <div className="admin-quick-grid">
        <Link href="/admin/applications" className="quick-card">
          <span className="quick-icon is-orange">
            <FileCheck2 size={21} />
          </span>
          <div>
            <strong>Applications</strong>
            <span>Review score, MoMo cashflow and guarantor. Approve or decline.</span>
          </div>
          <ArrowUpRight size={18} />
        </Link>
        <Link href="/admin/repayments" className="quick-card">
          <span className="quick-icon is-green">
            <CalendarClock size={21} />
          </span>
          <div>
            <strong>Repayments</strong>
            <span>Track daily and weekly installments. Run the daily check on demand.</span>
          </div>
          <ArrowUpRight size={18} />
        </Link>
        <Link href="/admin/lockouts" className="quick-card">
          <span className="quick-icon is-dark">
            <LockKeyhole size={21} />
          </span>
          <div>
            <strong>Lockouts</strong>
            <span>Pause a digital device or unlock it after a MoMo payment.</span>
          </div>
          <ArrowUpRight size={18} />
        </Link>
      </div>
    </div>
  );
}
