"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import {
  ArrowLeft,
  BadgeCheck,
  Building2,
  Check,
  LockKeyhole,
  RefreshCw,
  ShieldCheck,
  TrendingUp,
  Users,
} from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { formatRwf } from "@/lib/formatters";
import { CATEGORY_LABELS } from "@/lib/quote";
import type { Asset } from "@/lib/types";
import { InstallmentCalc } from "@/components/InstallmentCalc";

export default function AssetDetailPage() {
  const params = useParams<{ id: string }>();
  const key = Array.isArray(params.id) ? params.id[0] : params.id;
  const [asset, setAsset] = useState<Asset | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    api
      .getAsset(decodeURIComponent(key))
      .then((res) => {
        if (active) setAsset(res.asset);
      })
      .catch((err) => {
        if (active) setError(err instanceof ApiError ? err.message : "Could not load this tool.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [key, reloadKey]);

  if (loading) {
    return (
      <div className="page">
        <div className="container page-loading">
          <span className="spinner" aria-hidden="true" />
          <p>Loading your next tool…</p>
        </div>
      </div>
    );
  }

  if (error || !asset) {
    return (
      <div className="page">
        <div className="container narrow">
          <div className="empty-state">
            <h2>We could not find that tool.</h2>
            <p>{error ?? "It may have been removed from the pilot catalogue."}</p>
            <div className="button-row">
              <button className="btn btn-dark" type="button" onClick={() => setReloadKey((value) => value + 1)}>
                <RefreshCw size={16} /> Try again
              </button>
              <Link href="/catalog" className="btn btn-ghost">
                Back to tools
              </Link>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="page detail-page">
      <div className="container">
        <nav className="breadcrumbs" aria-label="Breadcrumb">
          <Link href="/catalog">
            <ArrowLeft size={15} /> Tools
          </Link>
          <span>/</span>
          <span>{asset.name}</span>
        </nav>

        <div className="detail-grid">
          <div className="detail-left">
            <div className="detail-media">
              <img src={asset.image_url} alt={asset.name} />
              <span className="asset-cat">{CATEGORY_LABELS[asset.category] ?? asset.category}</span>
              <span className={`asset-shield ${asset.is_digital ? "is-digital" : "is-guarantor"}`}>
                {asset.is_digital ? <LockKeyhole size={12} strokeWidth={2.4} /> : <Users size={12} strokeWidth={2.4} />}
                {asset.is_digital ? "Remote lock ready" : "Guarantor-backed"}
              </span>
            </div>

            <div className="detail-story">
              <h1>{asset.name}</h1>
              <p className="detail-tagline">{asset.tagline}</p>
              <p className="detail-description">{asset.description}</p>

              <div className="detail-facts">
                <div className="fact-card">
                  <span className="fact-icon">
                    <TrendingUp size={18} />
                  </span>
                  <div>
                    <span>Built for</span>
                    <strong>{asset.income_use}</strong>
                  </div>
                </div>
                <div className="fact-card">
                  <span className="fact-icon fact-icon-gold">
                    <BadgeCheck size={18} />
                  </span>
                  <div>
                    <span>Indicative income lift</span>
                    <strong>Up to {formatRwf(asset.income_lift_rwf)} / month</strong>
                  </div>
                </div>
                <div className="fact-card">
                  <span className="fact-icon fact-icon-neutral">
                    <Building2 size={18} />
                  </span>
                  <div>
                    <span>Supplied by</span>
                    <strong>
                      {asset.distributor?.name ?? "Kora partner distributor"} · {asset.distributor?.location}
                    </strong>
                  </div>
                </div>
              </div>
              <p className="fine-print">
                Income lift is an indicative pilot estimate, not a guarantee. Your result depends on how you use the
                tool.
              </p>

              <div className="protection-note">
                {asset.is_digital && asset.mdm_enabled ? (
                  <>
                    <LockKeyhole size={19} />
                    <div>
                      <strong>Smart protection for a digital tool.</strong>
                      <p>
                        If an installment is still unpaid after a 2-day grace period, the device pauses. Clear the
                        overdue amount with MoMo and it unlocks instantly. Kora keeps ownership until your final
                        payment.
                      </p>
                    </div>
                  </>
                ) : (
                  <>
                    <ShieldCheck size={19} />
                    <div>
                      <strong>No black box. Still protected.</strong>
                      <p>
                        This physical tool is backed by your six-month MoMo cashflow score and a guarantor. Kora keeps
                        ownership until your final payment, then the tool is yours.
                      </p>
                    </div>
                  </>
                )}
              </div>

              <div className="detail-stock-row">
                <span className={`stock-pill ${asset.in_stock ? "" : "is-empty"}`}>
                  <Check size={14} /> {asset.in_stock ? `${asset.units_in_stock} in stock at ${asset.distributor?.name ?? "the distributor"}` : "Out of stock at the distributor"}
                </span>
                <span className="fine-print">Pickup arranged with the Kigali distributor after approval.</span>
              </div>
            </div>
          </div>

          <aside className="detail-right">
            <InstallmentCalc asset={asset} />
          </aside>
        </div>
      </div>
    </div>
  );
}
