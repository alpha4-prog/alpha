"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { ArrowRight, Info, LockKeyhole, ShieldCheck } from "lucide-react";
import type { Asset } from "@/lib/types";
import { formatRwf } from "@/lib/formatters";
import { clamp, computeQuote } from "@/lib/quote";

export function InstallmentCalc({
  asset,
  initialDown,
  initialMonths,
  initialFrequency,
}: {
  asset: Asset;
  initialDown?: number;
  initialMonths?: number;
  initialFrequency?: "daily" | "weekly";
}) {
  const minDown = Math.round(asset.min_down_pct);
  const maxDown = Math.round(asset.max_down_pct);
  const firstDown = clamp(Math.round(initialDown ?? asset.default_down_pct), minDown, maxDown);
  const firstMonths = asset.terms.includes(initialMonths ?? 0) ? (initialMonths as number) : asset.default_term_months;
  const [downPct, setDownPct] = useState(firstDown);
  const [months, setMonths] = useState(firstMonths);
  const [frequency, setFrequency] = useState<"daily" | "weekly">(initialFrequency === "daily" ? "daily" : "weekly");

  const quote = useMemo(() => computeQuote(asset, downPct, months, frequency), [asset, downPct, months, frequency]);
  const perLabel = frequency === "daily" ? "day" : "week";
  const applyHref = `/apply?asset=${encodeURIComponent(asset.slug)}&down=${downPct}&months=${months}&freq=${frequency}`;
  const outOfStock = asset.units_in_stock <= 0;

  return (
    <div className="calc">
      <div className="calc-top">
        <div>
          <p className="eyebrow">Build your plan</p>
          <h3>One tool. One clear weekly or daily amount.</h3>
        </div>
        <div className="segmented" role="group" aria-label="Repayment frequency">
          <button
            type="button"
            className={frequency === "weekly" ? "is-active" : ""}
            aria-pressed={frequency === "weekly"}
            onClick={() => setFrequency("weekly")}
          >
            Weekly
          </button>
          <button
            type="button"
            className={frequency === "daily" ? "is-active" : ""}
            aria-pressed={frequency === "daily"}
            onClick={() => setFrequency("daily")}
          >
            Daily
          </button>
        </div>
      </div>

      <div className="calc-control">
        <div className="calc-control-head">
          <label htmlFor="down-payment">Down payment today</label>
          <div className="calc-control-value">
            <strong>{formatRwf(quote.down_payment)}</strong>
            <span className="pct-chip">{downPct}%</span>
          </div>
        </div>
        <input
          id="down-payment"
          className="range"
          type="range"
          min={minDown}
          max={maxDown}
          step={1}
          value={downPct}
          disabled={minDown === maxDown}
          onChange={(event) => setDownPct(Number(event.target.value))}
          style={{ ["--range-progress" as string]: `${((downPct - minDown) / Math.max(1, maxDown - minDown)) * 100}%` }}
        />
        <div className="range-labels">
          <span>{minDown}% minimum</span>
          <span>{maxDown}% maximum</span>
        </div>
      </div>

      <div className="calc-control">
        <div className="calc-control-head">
          <span className="calc-label">Choose your term</span>
          <span className="muted-small">Flat service charge: {quote.markup_pct}%</span>
        </div>
        <div className="term-options" role="group" aria-label="Repayment term">
          {asset.terms.map((term) => {
            const markup = term === 6 ? asset.markup_6m : term === 9 ? asset.markup_9m : asset.markup_12m;
            const active = months === term;
            return (
              <button
                key={term}
                type="button"
                className={`term-btn ${active ? "is-active" : ""}`}
                aria-pressed={active}
                onClick={() => setMonths(term)}
              >
                <strong>{term} months</strong>
                <span>{markup}% flat</span>
              </button>
            );
          })}
        </div>
      </div>

      <div className="calc-hero">
        <div>
          <span className="calc-hero-label">You pay</span>
          <div className="calc-hero-amount">
            <strong>{formatRwf(quote.installment_amount)}</strong>
            <span>/ {perLabel}</span>
          </div>
          <p>
            {quote.installment_count} {frequency} payments · last payment {formatRwf(quote.last_installment_amount)}
          </p>
        </div>
        <div className="calc-hero-side">
          <span>About</span>
          <strong>{formatRwf(quote.monthly_equivalent)}</strong>
          <span>per month</span>
        </div>
      </div>
      {frequency === "daily" && <p className="calc-footnote">Daily plans collect 26 days a month, Monday to Saturday.</p>}

      <dl className="calc-breakdown">
        <div>
          <dt>Tool cash price</dt>
          <dd>{formatRwf(quote.cash_price)}</dd>
        </div>
        <div>
          <dt>Down payment today</dt>
          <dd>{formatRwf(quote.down_payment)}</dd>
        </div>
        <div>
          <dt>Amount financed</dt>
          <dd>{formatRwf(quote.financed_amount)}</dd>
        </div>
        <div>
          <dt>Flat service charge ({quote.markup_pct}%)</dt>
          <dd>{formatRwf(quote.markup_amount)}</dd>
        </div>
        <div>
          <dt>Total in installments</dt>
          <dd>{formatRwf(quote.total_payable)}</dd>
        </div>
        <div className="calc-total">
          <dt>Total cost of ownership</dt>
          <dd>{formatRwf(quote.total_cost)}</dd>
        </div>
      </dl>

      {outOfStock ? (
        <span className="btn btn-primary btn-lg calc-cta is-disabled" aria-disabled="true">
          Out of stock — check back soon
        </span>
      ) : (
        <Link href={applyHref} className="btn btn-primary btn-lg calc-cta">
          Apply for this tool <ArrowRight size={18} />
        </Link>
      )}

      <div className="calc-notes">
        <p>
          <Info size={15} /> No hidden fees. The service charge is fixed in RWF from day one.
        </p>
        <p>
          {asset.is_digital && asset.mdm_enabled ? (
            <>
              <LockKeyhole size={15} /> Remote lock applies if an installment runs 2+ days late. Pay and it unlocks
              instantly.
            </>
          ) : (
            <>
              <ShieldCheck size={15} /> Backed by your MoMo cashflow score and a guarantor. No land title needed.
            </>
          )}
        </p>
      </div>
    </div>
  );
}
