"use client";

import Link from "next/link";
import { useEffect, useMemo, useRef, useState, type ChangeEvent } from "react";
import { useSearchParams } from "next/navigation";
import {
  ArrowLeft,
  ArrowRight,
  BadgeCheck,
  Check,
  CheckCircle2,
  FileText,
  Info,
  LoaderCircle,
  LockKeyhole,
  ShieldCheck,
  Sparkles,
  Upload,
} from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { formatRwf } from "@/lib/formatters";
import { clamp, computeQuote } from "@/lib/quote";
import type { Application, Asset, DemoAccount, Quote, ScoreResult } from "@/lib/types";
import { ScoreGauge } from "./ScoreGauge";
import { StatusBadge } from "./StatusBadge";

type FormState = {
  full_name: string;
  phone: string;
  pin: string;
  national_id: string;
  occupation: string;
  business_location: string;
  monthly_income: string;
  momo_avg_monthly_inflow: string;
  momo_low_month_inflow: string;
  momo_avg_monthly_outflow: string;
  momo_avg_transactions: string;
  momo_statement_months: string;
  guarantor_name: string;
  guarantor_phone: string;
  guarantor_relationship: string;
  guarantor_consent: boolean;
  terms_accepted: boolean;
};

type FieldErrors = Partial<Record<keyof FormState | "asset" | "plan", string>>;

const EMPTY_FORM: FormState = {
  full_name: "",
  phone: "",
  pin: "",
  national_id: "",
  occupation: "",
  business_location: "",
  monthly_income: "",
  momo_avg_monthly_inflow: "",
  momo_low_month_inflow: "",
  momo_avg_monthly_outflow: "",
  momo_avg_transactions: "",
  momo_statement_months: "6",
  guarantor_name: "",
  guarantor_phone: "",
  guarantor_relationship: "",
  guarantor_consent: false,
  terms_accepted: false,
};

const STEP_LABELS = ["About you", "Your money", "Guarantor & review"];

function num(value: string): number {
  const parsed = Number(value.replace(/,/g, ""));
  return Number.isFinite(parsed) ? parsed : 0;
}

function isValidRwandaPhone(raw: string): boolean {
  let digits = raw.replace(/\D/g, "");
  if (digits.startsWith("250") && digits.length === 12) digits = `0${digits.slice(3)}`;
  else if (digits.length === 9 && digits.startsWith("7")) digits = `0${digits}`;
  return /^07[2389]\d{7}$/.test(digits);
}

function FieldError({ message }: { message?: string }) {
  if (!message) return null;
  return <p className="field-error">{message}</p>;
}

function FileField({
  id,
  label,
  helper,
  file,
  onChange,
}: {
  id: string;
  label: string;
  helper: string;
  file: File | null;
  onChange: (file: File | null) => void;
}) {
  return (
    <div className="file-field">
      <label htmlFor={id} className="file-drop">
        <span className="file-icon">
          <Upload size={19} />
        </span>
        <span className="file-copy">
          <strong>{file ? file.name : label}</strong>
          <span>{file ? `${(file.size / 1024).toFixed(0)} KB · click to replace` : helper}</span>
        </span>
        <input
          id={id}
          type="file"
          accept=".jpg,.jpeg,.png,.webp,.pdf,image/jpeg,image/png,image/webp,application/pdf"
          onChange={(event) => onChange(event.target.files?.[0] ?? null)}
        />
      </label>
      {file && (
        <button type="button" className="file-clear" onClick={() => onChange(null)}>
          Remove file
        </button>
      )}
    </div>
  );
}

export function ApplyFlow() {
  const searchParams = useSearchParams();
  const { user, loading: authLoading, signIn } = useAuth();

  const [step, setStep] = useState(1);
  const [assets, setAssets] = useState<Asset[]>([]);
  const [assetsLoading, setAssetsLoading] = useState(true);
  const [assetsError, setAssetsError] = useState<string | null>(null);
  const [assetSlug, setAssetSlug] = useState("");
  const [downPct, setDownPct] = useState(15);
  const [months, setMonths] = useState(9);
  const [frequency, setFrequency] = useState<"daily" | "weekly">("weekly");
  const [planReady, setPlanReady] = useState(false);

  const [form, setForm] = useState<FormState>(EMPTY_FORM);
  const [errors, setErrors] = useState<FieldErrors>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [idFile, setIdFile] = useState<File | null>(null);
  const [momoFile, setMomoFile] = useState<File | null>(null);

  const [precheck, setPrecheck] = useState<ScoreResult | null>(null);
  const [precheckLoading, setPrecheckLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState<Application | null>(null);
  const [demoAccount, setDemoAccount] = useState<DemoAccount | null>(null);
  const topRef = useRef<HTMLDivElement>(null);

  const signedIn = !authLoading && user?.role === "customer";
  const selectedAsset = useMemo(
    () => assets.find((asset) => asset.slug === assetSlug) ?? null,
    [assets, assetSlug],
  );

  const quote: Quote | null = useMemo(() => {
    if (!selectedAsset || !planReady) return null;
    if (!selectedAsset.terms.includes(months)) return null;
    return computeQuote(selectedAsset, downPct, months, frequency);
  }, [selectedAsset, planReady, downPct, months, frequency]);

  // Load catalogue and demo availability.
  useEffect(() => {
    let active = true;
    api
      .getAssets()
      .then((res) => {
        if (active) setAssets(res.assets);
      })
      .catch((err) => {
        if (active) setAssetsError(err instanceof ApiError ? err.message : "Could not load tools.");
      })
      .finally(() => {
        if (active) setAssetsLoading(false);
      });
    api
      .demoAccounts()
      .then((res) => {
        if (active) setDemoAccount(res.accounts.find((item) => item.role === "customer") ?? null);
      })
      .catch(() => undefined);
    return () => {
      active = false;
    };
  }, []);

  // Apply the plan chosen on the asset detail page once the catalogue is loaded.
  useEffect(() => {
    if (!assets.length) return;
    const requestedSlug = searchParams.get("asset");
    const requested = assets.find((asset) => asset.slug === requestedSlug);
    const initial = requested ?? assets.find((asset) => asset.in_stock) ?? assets[0];
    const requestedDown = Number(searchParams.get("down"));
    const requestedMonths = Number(searchParams.get("months"));
    const requestedFreq = searchParams.get("freq");
    setAssetSlug(initial.slug);
    setDownPct(
      clamp(
        Number.isFinite(requestedDown) && requestedDown > 0 ? Math.round(requestedDown) : Math.round(initial.default_down_pct),
        Math.round(initial.min_down_pct),
        Math.round(initial.max_down_pct),
      ),
    );
    setMonths(initial.terms.includes(requestedMonths) ? requestedMonths : initial.default_term_months);
    setFrequency(requestedFreq === "daily" ? "daily" : "weekly");
    setPlanReady(true);
    // Only react to the first catalogue load; later plan changes are user-driven.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [assets]);

  // Prefill from the signed-in customer.
  useEffect(() => {
    if (authLoading || !user || user.role !== "customer") return;
    setForm((prev) => ({
      ...prev,
      full_name: prev.full_name || user.full_name || "",
      phone: user.phone || prev.phone,
      national_id: prev.national_id || user.national_id || "",
      occupation: prev.occupation || user.occupation || "",
      business_location: prev.business_location || user.business_location || "",
      monthly_income: prev.monthly_income || (user.monthly_income ? String(user.monthly_income) : ""),
    }));
  }, [authLoading, user]);

  // Live pre-check while the customer is on the last step.
  useEffect(() => {
    if (step !== 3 || !selectedAsset) return;
    const inflow = num(form.momo_avg_monthly_inflow);
    const low = num(form.momo_low_month_inflow);
    const outflow = num(form.momo_avg_monthly_outflow);
    const tx = num(form.momo_avg_transactions);
    const statementMonths = num(form.momo_statement_months);
    if (inflow <= 0 || low < 0 || low > inflow || outflow < 0 || tx < 0 || statementMonths < 1) {
      setPrecheck(null);
      return;
    }
    let active = true;
    setPrecheckLoading(true);
    const timer = window.setTimeout(() => {
      api
        .precheckCashflow({
          asset_id: selectedAsset.id,
          down_payment_pct: downPct,
          months,
          frequency,
          momo_avg_monthly_inflow: inflow,
          momo_low_month_inflow: low,
          momo_avg_monthly_outflow: outflow,
          momo_avg_transactions: tx,
          momo_statement_months: statementMonths,
          applicant_phone: form.phone,
          guarantor: {
            full_name: form.guarantor_name,
            phone: form.guarantor_phone,
            relationship: form.guarantor_relationship,
            consented: form.guarantor_consent,
          },
        })
        .then((res) => {
          if (active) setPrecheck(res);
        })
        .catch(() => {
          if (active) setPrecheck(null);
        })
        .finally(() => {
          if (active) setPrecheckLoading(false);
        });
    }, 450);
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [
    step,
    selectedAsset,
    downPct,
    months,
    frequency,
    form.momo_avg_monthly_inflow,
    form.momo_low_month_inflow,
    form.momo_avg_monthly_outflow,
    form.momo_avg_transactions,
    form.momo_statement_months,
    form.phone,
    form.guarantor_name,
    form.guarantor_phone,
    form.guarantor_relationship,
    form.guarantor_consent,
  ]);

  function scrollTop() {
    topRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function update<K extends keyof FormState>(key: K, value: FormState[K]) {
    setForm((prev) => ({ ...prev, [key]: value }));
    setErrors((prev) => {
      if (!prev[key]) return prev;
      const next = { ...prev };
      delete next[key];
      return next;
    });
  }

  function handleAssetChange(slug: string) {
    const asset = assets.find((item) => item.slug === slug);
    if (!asset) return;
    setAssetSlug(slug);
    setDownPct(clamp(Math.round(asset.default_down_pct), Math.round(asset.min_down_pct), Math.round(asset.max_down_pct)));
    setMonths(asset.default_term_months);
    setErrors((prev) => ({ ...prev, asset: undefined }));
  }

  function fillDemo() {
    if (!demoAccount) return;
    setForm({
      full_name: demoAccount.name || "Amina Uwase",
      phone: demoAccount.phone ?? "0788123456",
      pin: demoAccount.pin ?? "1234",
      national_id: "1199580012345678",
      occupation: "Juice bar owner",
      business_location: "Kimironko Market, Gasabo",
      monthly_income: "210000",
      momo_avg_monthly_inflow: "195000",
      momo_low_month_inflow: "160000",
      momo_avg_monthly_outflow: "95000",
      momo_avg_transactions: "58",
      momo_statement_months: "6",
      guarantor_name: "Grace Uwase",
      guarantor_phone: "0788990011",
      guarantor_relationship: "Sister",
      guarantor_consent: true,
      terms_accepted: true,
    });
    if (assets.some((asset) => asset.slug === "commercial-blender")) {
      setAssetSlug("commercial-blender");
      setDownPct(15);
      setMonths(9);
      setFrequency("weekly");
    }
    setErrors({});
    setFormError(null);
  }

  function validateStep1(): FieldErrors {
    const next: FieldErrors = {};
    if (!signedIn && !selectedAsset) next.asset = "Choose a tool to finance.";
    if (form.full_name.trim().length < 3) next.full_name = "Enter your full name as it appears on your National ID.";
    if (!isValidRwandaPhone(form.phone)) next.phone = "Enter a valid Rwanda mobile number, for example 0788 123 456.";
    if (!signedIn && !/^\d{4}$/.test(form.pin)) next.pin = "Choose a 4-digit PIN.";
    if (!/^\d{16}$/.test(form.national_id.replace(/\D/g, ""))) next.national_id = "Your National ID must have 16 digits.";
    if (form.occupation.trim().length < 2) next.occupation = "Tell us what work you do.";
    if (form.business_location.trim().length < 2) next.business_location = "Where do you work or sell?";
    if (num(form.monthly_income) <= 0) next.monthly_income = "Enter your average monthly income in RWF.";
    return next;
  }

  function validateStep2(): FieldErrors {
    const next: FieldErrors = {};
    const inflow = num(form.momo_avg_monthly_inflow);
    const low = num(form.momo_low_month_inflow);
    const outflow = num(form.momo_avg_monthly_outflow);
    const tx = num(form.momo_avg_transactions);
    const statementMonths = num(form.momo_statement_months);
    if (inflow <= 0) next.momo_avg_monthly_inflow = "Enter the average money you receive each month.";
    if (low < 0) next.momo_low_month_inflow = "This cannot be negative.";
    else if (inflow > 0 && low > inflow) next.momo_low_month_inflow = "The slowest month cannot be higher than the average.";
    if (outflow < 0) next.momo_avg_monthly_outflow = "This cannot be negative.";
    if (tx < 0) next.momo_avg_transactions = "This cannot be negative.";
    if (statementMonths < 1 || statementMonths > 6) next.momo_statement_months = "Choose between 1 and 6 months.";
    if (selectedAsset && !selectedAsset.in_stock) next.asset = "This tool is out of stock. Go back and choose another tool.";
    return next;
  }

  function validateStep3(): FieldErrors {
    const next: FieldErrors = {};
    if (form.guarantor_name.trim().length < 3) next.guarantor_name = "Enter your guarantor's full name.";
    if (!isValidRwandaPhone(form.guarantor_phone)) next.guarantor_phone = "Enter a valid Rwanda mobile number for your guarantor.";
    else if (isValidRwandaPhone(form.phone)) {
      let g = form.guarantor_phone.replace(/\D/g, "");
      let p = form.phone.replace(/\D/g, "");
      if (g.startsWith("250")) g = `0${g.slice(3)}`;
      if (p.startsWith("250")) p = `0${p.slice(3)}`;
      if (g === p) next.guarantor_phone = "Your guarantor must use a different phone number from yours.";
    }
    if (form.guarantor_relationship.trim().length < 2) next.guarantor_relationship = "Tell us how you know your guarantor.";
    if (!form.guarantor_consent) next.guarantor_consent = "Confirm that your guarantor agreed to back this application.";
    if (!form.terms_accepted) next.terms_accepted = "Confirm that you understand the hire-purchase terms.";
    return next;
  }

  function goNext() {
    setFormError(null);
    if (step === 1) {
      const next = validateStep1();
      setErrors(next);
      if (Object.keys(next).length === 0) {
        setStep(2);
        scrollTop();
      }
      return;
    }
    if (step === 2) {
      const next = validateStep2();
      setErrors(next);
      if (Object.keys(next).length === 0) {
        setStep(3);
        scrollTop();
      }
    }
  }

  function goBack() {
    setFormError(null);
    setErrors({});
    setStep((value) => Math.max(1, value - 1));
    scrollTop();
  }

  async function submitApplication() {
    setFormError(null);
    const next = validateStep3();
    if (step === 2) Object.assign(next, validateStep2());
    if (step === 1) Object.assign(next, validateStep1());
    setErrors(next);
    if (Object.keys(next).length > 0) return;
    if (!selectedAsset) return;

    setSubmitting(true);
    try {
      const data = new FormData();
      data.append("asset_id", String(selectedAsset.id));
      data.append("full_name", form.full_name.trim());
      data.append("phone", form.phone.trim());
      if (!signedIn) data.append("pin", form.pin);
      data.append("national_id", form.national_id.trim());
      data.append("occupation", form.occupation.trim());
      data.append("business_location", form.business_location.trim());
      data.append("monthly_income", String(num(form.monthly_income)));
      data.append("momo_avg_monthly_inflow", String(num(form.momo_avg_monthly_inflow)));
      data.append("momo_low_month_inflow", String(num(form.momo_low_month_inflow)));
      data.append("momo_avg_monthly_outflow", String(num(form.momo_avg_monthly_outflow)));
      data.append("momo_avg_transactions", String(num(form.momo_avg_transactions)));
      data.append("momo_statement_months", String(num(form.momo_statement_months)));
      data.append("guarantor_name", form.guarantor_name.trim());
      data.append("guarantor_phone", form.guarantor_phone.trim());
      data.append("guarantor_relationship", form.guarantor_relationship.trim());
      data.append("guarantor_consent", String(form.guarantor_consent));
      data.append("down_payment_pct", String(downPct));
      data.append("term_months", String(months));
      data.append("frequency", frequency);
      if (idFile) data.append("id_document", idFile);
      if (momoFile) data.append("momo_statement", momoFile);

      const res = await api.submitApplication(data);
      signIn(res.access_token, res.user);
      setResult(res.application);
      setStep(4);
      scrollTop();
    } catch (err) {
      const message = err instanceof ApiError ? err.message : "Could not submit your application. Try again.";
      if (err instanceof ApiError && err.status === 401) {
        setErrors({ pin: message });
        setStep(1);
        scrollTop();
      } else {
        setFormError(message);
      }
    } finally {
      setSubmitting(false);
    }
  }

  const canUseDemo =
    !!demoAccount && (!signedIn || (user?.phone ?? "") === (demoAccount.phone ?? ""));

  if (assetsLoading) {
    return (
      <div className="page apply-page">
        <div className="container page-loading">
          <span className="spinner" aria-hidden="true" />
          <p>Loading your application…</p>
        </div>
      </div>
    );
  }

  if (assetsError || assets.length === 0) {
    return (
      <div className="page apply-page">
        <div className="container narrow">
          <div className="empty-state">
            <h2>We could not load the catalogue.</h2>
            <p>{assetsError ?? "There are no tools available right now. Please check back soon."}</p>
            <Link href="/catalog" className="btn btn-dark">
              Back to tools
            </Link>
          </div>
        </div>
      </div>
    );
  }

  const recLabel =
    result?.recommendation === "approve"
      ? "Strong fit for the pilot rule"
      : result?.recommendation === "review"
        ? "Needs a quick manual review"
        : "May need a smaller tool or longer term";

  return (
    <div className="page apply-page" ref={topRef}>
      <div className="container">
        {step < 4 && (
          <>
            <div className="apply-head">
              <div>
                <p className="eyebrow">3-step onboarding</p>
                <h1>
                  Let&apos;s get you <em>working.</em>
                </h1>
                <p className="page-hero-lead">
                  Have your National ID and your MoMo statement nearby. You will also need one guarantor who agrees to
                  back you.
                </p>
              </div>
              {canUseDemo && (
                <button type="button" className="demo-fill-btn" onClick={fillDemo}>
                  <Sparkles size={15} /> Fill with Amina&apos;s demo details
                </button>
              )}
            </div>

            <ol className="stepper" aria-label="Application progress">
              {STEP_LABELS.map((label, index) => {
                const number = index + 1;
                const state = number < step ? "done" : number === step ? "active" : "upcoming";
                return (
                  <li key={label} className={`stepper-item is-${state}`}>
                    <span className="stepper-num">{number < step ? <Check size={15} /> : number}</span>
                    <span className="stepper-label">{label}</span>
                  </li>
                );
              })}
            </ol>
          </>
        )}

        {step === 4 && result ? (
          <div className="apply-result">
            <div className="result-card">
              <div className="result-icon">
                <CheckCircle2 size={36} />
              </div>
              <p className="eyebrow">Application received</p>
              <h1>
                Thanks, {form.full_name.trim().split(/\s+/)[0] || "friend"}. <em>We&apos;re on it.</em>
              </h1>
              <p className="result-lead">{result.asset_full?.name ?? result.asset.name} · Reference {result.application_ref}</p>

              <div className="result-score-row">
                <ScoreGauge score={result.score} riskBand={result.risk_band} size={150} />
                <div className="result-score-copy">
                  <StatusBadge status="submitted" label="Under review" />
                  <h3>{recLabel}</h3>
                  <p>
                    {Array.isArray(result.score_factors)
                      ? ""
                      : (result.score_factors as { summary?: string })?.summary ??
                        "The credit team will review your application and MoMo numbers."}
                  </p>
                  <div className="result-terms">
                    <span>
                      Pay today <strong>{formatRwf(result.down_payment)}</strong>
                    </span>
                    <span>
                      Then <strong>{formatRwf(result.installment_amount)}</strong> / {result.frequency === "daily" ? "day" : "week"}
                    </span>
                    <span>
                      Total in installments <strong>{formatRwf(result.total_payable)}</strong>
                    </span>
                  </div>
                </div>
              </div>

              <div className="next-steps">
                <h3>What happens next</h3>
                <ol>
                  <li>
                    <span>1</span>
                    <div>
                      <strong>Credit team review</strong>
                      <p>We check your MoMo numbers, National ID and guarantor. Most pilot decisions take one business day.</p>
                    </div>
                  </li>
                  <li>
                    <span>2</span>
                    <div>
                      <strong>WhatsApp confirmation</strong>
                      <p>We message you on {form.phone} when a decision is ready. Track the status in your dashboard.</p>
                    </div>
                  </li>
                  <li>
                    <span>3</span>
                    <div>
                      <strong>Sign and collect</strong>
                      <p>Pay your down payment, sign the hire-purchase agreement and arrange pickup with the distributor.</p>
                    </div>
                  </li>
                </ol>
              </div>

              <div className="result-actions">
                <Link href="/dashboard" className="btn btn-primary btn-lg">
                  Go to my dashboard <ArrowRight size={17} />
                </Link>
                <Link href="/catalog" className="btn btn-ghost btn-lg">
                  Browse more tools
                </Link>
              </div>
            </div>
          </div>
        ) : (
          <div className="apply-grid">
            <div className="apply-main">
              {formError && (
                <div className="form-banner is-error" role="alert">
                  <Info size={17} />
                  <span>{formError}</span>
                </div>
              )}

              {step === 1 && (
                <section className="form-card" aria-labelledby="step1-title">
                  <div className="form-card-head">
                    <span className="form-step-tag">Step 1 of 3</span>
                    <h2 id="step1-title">About you and the tool</h2>
                    <p>We use this to check your identity and prepare your hire-purchase agreement.</p>
                  </div>

                  {signedIn ? (
                    <div className="signed-in-note">
                      <BadgeCheck size={17} /> Signed in as <strong>{user.full_name}</strong> ({user.phone}). Application
                      will be saved to this account.
                    </div>
                  ) : (
                    <div className="hint-banner">
                      <Info size={16} /> Already have a Kora account? Enter the same phone number and your 4-digit PIN.
                    </div>
                  )}

                  <div className="field">
                    <label htmlFor="asset">Tool you are applying for</label>
                    <select
                      id="asset"
                      className={`input ${errors.asset ? "has-error" : ""}`}
                      value={assetSlug}
                      onChange={(event) => handleAssetChange(event.target.value)}
                    >
                      {assets.map((asset) => (
                        <option key={asset.id} value={asset.slug} disabled={!asset.in_stock && asset.slug !== assetSlug}>
                          {asset.name} · {formatRwf(asset.cash_price)}
                          {asset.in_stock ? "" : " (out of stock)"}
                        </option>
                      ))}
                    </select>
                    <FieldError message={errors.asset} />
                    {selectedAsset && (
                      <p className="field-hint">
                        Supplied by {selectedAsset.distributor?.name} · {selectedAsset.units_in_stock} in stock
                      </p>
                    )}
                  </div>

                  <div className="form-grid-2">
                    <div className="field">
                      <label htmlFor="full_name">Full name (as on National ID)</label>
                      <input
                        id="full_name"
                        className={`input ${errors.full_name ? "has-error" : ""}`}
                        value={form.full_name}
                        onChange={(event) => update("full_name", event.target.value)}
                        placeholder="e.g. Amina Uwase"
                        autoComplete="name"
                      />
                      <FieldError message={errors.full_name} />
                    </div>
                    <div className="field">
                      <label htmlFor="phone">MoMo phone number</label>
                      <input
                        id="phone"
                        className={`input ${errors.phone ? "has-error" : ""}`}
                        value={form.phone}
                        onChange={(event) => update("phone", event.target.value)}
                        placeholder="0788 123 456"
                        inputMode="tel"
                        autoComplete="tel"
                      />
                      <FieldError message={errors.phone} />
                    </div>
                    <div className="field">
                      <label htmlFor="national_id">National ID number</label>
                      <input
                        id="national_id"
                        className={`input ${errors.national_id ? "has-error" : ""}`}
                        value={form.national_id}
                        onChange={(event) => update("national_id", event.target.value)}
                        placeholder="16 digits"
                        inputMode="numeric"
                        maxLength={16}
                      />
                      <FieldError message={errors.national_id} />
                    </div>
                    {!signedIn ? (
                      <div className="field">
                        <label htmlFor="pin">Create a 4-digit PIN</label>
                        <input
                          id="pin"
                          className={`input ${errors.pin ? "has-error" : ""}`}
                          value={form.pin}
                          onChange={(event) => update("pin", event.target.value.replace(/\D/g, "").slice(0, 4))}
                          placeholder="••••"
                          inputMode="numeric"
                          type="password"
                          autoComplete="new-password"
                          maxLength={4}
                        />
                        <FieldError message={errors.pin} />
                        <p className="field-hint">You will use it to sign in and check your payments.</p>
                      </div>
                    ) : (
                      <div className="field">
                        <label htmlFor="occupation">What work do you do?</label>
                        <input
                          id="occupation"
                          className={`input ${errors.occupation ? "has-error" : ""}`}
                          value={form.occupation}
                          onChange={(event) => update("occupation", event.target.value)}
                          placeholder="e.g. Juice bar owner"
                        />
                        <FieldError message={errors.occupation} />
                      </div>
                    )}
                    {!signedIn && (
                      <div className="field">
                        <label htmlFor="occupation">What work do you do?</label>
                        <input
                          id="occupation"
                          className={`input ${errors.occupation ? "has-error" : ""}`}
                          value={form.occupation}
                          onChange={(event) => update("occupation", event.target.value)}
                          placeholder="e.g. Juice bar owner"
                        />
                        <FieldError message={errors.occupation} />
                      </div>
                    )}
                    <div className="field">
                      <label htmlFor="business_location">Where do you work or sell?</label>
                      <input
                        id="business_location"
                        className={`input ${errors.business_location ? "has-error" : ""}`}
                        value={form.business_location}
                        onChange={(event) => update("business_location", event.target.value)}
                        placeholder="e.g. Kimironko Market, Gasabo"
                      />
                      <FieldError message={errors.business_location} />
                    </div>
                    <div className="field">
                      <label htmlFor="monthly_income">Average monthly income (RWF)</label>
                      <input
                        id="monthly_income"
                        className={`input ${errors.monthly_income ? "has-error" : ""}`}
                        value={form.monthly_income}
                        onChange={(event) => update("monthly_income", event.target.value.replace(/[^\d]/g, ""))}
                        placeholder="e.g. 210000"
                        inputMode="numeric"
                      />
                      <FieldError message={errors.monthly_income} />
                    </div>
                  </div>

                  <div className="field">
                    <label>National ID photo or PDF</label>
                    <FileField
                      id="id_document"
                      label="Upload your National ID"
                      helper="JPG, PNG, WEBP or PDF · up to 5 MB · optional in the pilot demo"
                      file={idFile}
                      onChange={setIdFile}
                    />
                  </div>

                  <div className="form-actions">
                    <span className="form-actions-note">Next: your six-month MoMo cashflow.</span>
                    <button type="button" className="btn btn-primary btn-lg" onClick={goNext}>
                      Continue <ArrowRight size={17} />
                    </button>
                  </div>
                </section>
              )}

              {step === 2 && selectedAsset && quote && (
                <section className="form-card" aria-labelledby="step2-title">
                  <div className="form-card-head">
                    <span className="form-step-tag">Step 2 of 3</span>
                    <h2 id="step2-title">Your money and your plan</h2>
                    <p>Adjust your plan, then tell us what your MoMo account shows over the last six months.</p>
                  </div>

                  <div className="plan-editor">
                    <div className="plan-editor-row">
                      <div>
                        <label htmlFor="apply-down" className="calc-label">
                          Down payment today
                        </label>
                        <p className="field-hint">
                          {downPct}% of {formatRwf(selectedAsset.cash_price)} = <strong>{formatRwf(quote.down_payment)}</strong>
                        </p>
                      </div>
                      <input
                        id="apply-down"
                        className="range range-compact"
                        type="range"
                        min={Math.round(selectedAsset.min_down_pct)}
                        max={Math.round(selectedAsset.max_down_pct)}
                        step={1}
                        value={downPct}
                        onChange={(event) => setDownPct(Number(event.target.value))}
                        style={{
                          ["--range-progress" as string]: `${
                            ((downPct - Math.round(selectedAsset.min_down_pct)) /
                              Math.max(1, Math.round(selectedAsset.max_down_pct) - Math.round(selectedAsset.min_down_pct))) *
                            100
                          }%`,
                        }}
                      />
                    </div>
                    <div className="plan-editor-row">
                      <div>
                        <span className="calc-label">Term</span>
                        <p className="field-hint">Flat service charge {quote.markup_pct}% on the amount financed.</p>
                      </div>
                      <div className="term-options term-options-compact" role="group" aria-label="Term">
                        {selectedAsset.terms.map((term) => (
                          <button
                            key={term}
                            type="button"
                            className={`term-btn ${months === term ? "is-active" : ""}`}
                            aria-pressed={months === term}
                            onClick={() => setMonths(term)}
                          >
                            <strong>{term} mo</strong>
                            <span>{term === 6 ? selectedAsset.markup_6m : term === 9 ? selectedAsset.markup_9m : selectedAsset.markup_12m}%</span>
                          </button>
                        ))}
                      </div>
                    </div>
                    <div className="plan-editor-row">
                      <div>
                        <span className="calc-label">Repayment rhythm</span>
                        <p className="field-hint">Match how the money comes into your business.</p>
                      </div>
                      <div className="segmented" role="group" aria-label="Frequency">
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
                  </div>

                  <div className="momo-help">
                    <FileText size={18} />
                    <p>
                      <strong>Where do these numbers come from?</strong> Open your MoMo statement for the last six months.
                      Add the money you received each month and divide by six for the average. Use your slowest month for
                      the lowest figure. Count the payments you received in a typical month for transactions.
                    </p>
                  </div>

                  {errors.asset && (
                    <div className="form-banner is-error" role="alert">
                      <Info size={17} />
                      <span>{errors.asset}</span>
                    </div>
                  )}

                  <div className="form-grid-2">
                    <div className="field">
                      <label htmlFor="momo_inflow">Average money received per month (RWF)</label>
                      <input
                        id="momo_inflow"
                        className={`input ${errors.momo_avg_monthly_inflow ? "has-error" : ""}`}
                        value={form.momo_avg_monthly_inflow}
                        onChange={(event) => update("momo_avg_monthly_inflow", event.target.value.replace(/[^\d]/g, ""))}
                        placeholder="e.g. 195000"
                        inputMode="numeric"
                      />
                      <FieldError message={errors.momo_avg_monthly_inflow} />
                    </div>
                    <div className="field">
                      <label htmlFor="momo_low">Slowest month&apos;s money received (RWF)</label>
                      <input
                        id="momo_low"
                        className={`input ${errors.momo_low_month_inflow ? "has-error" : ""}`}
                        value={form.momo_low_month_inflow}
                        onChange={(event) => update("momo_low_month_inflow", event.target.value.replace(/[^\d]/g, ""))}
                        placeholder="e.g. 160000"
                        inputMode="numeric"
                      />
                      <FieldError message={errors.momo_low_month_inflow} />
                    </div>
                    <div className="field">
                      <label htmlFor="momo_outflow">Average money sent out per month (RWF)</label>
                      <input
                        id="momo_outflow"
                        className={`input ${errors.momo_avg_monthly_outflow ? "has-error" : ""}`}
                        value={form.momo_avg_monthly_outflow}
                        onChange={(event) => update("momo_avg_monthly_outflow", event.target.value.replace(/[^\d]/g, ""))}
                        placeholder="e.g. 95000"
                        inputMode="numeric"
                      />
                      <FieldError message={errors.momo_avg_monthly_outflow} />
                      <p className="field-hint">Stock, rent, transport and other business costs.</p>
                    </div>
                    <div className="field">
                      <label htmlFor="momo_tx">Payments received per month</label>
                      <input
                        id="momo_tx"
                        className={`input ${errors.momo_avg_transactions ? "has-error" : ""}`}
                        value={form.momo_avg_transactions}
                        onChange={(event) => update("momo_avg_transactions", event.target.value.replace(/[^\d]/g, ""))}
                        placeholder="e.g. 58"
                        inputMode="numeric"
                      />
                      <FieldError message={errors.momo_avg_transactions} />
                    </div>
                    <div className="field">
                      <label htmlFor="momo_months">Months of MoMo history you are sharing</label>
                      <select
                        id="momo_months"
                        className={`input ${errors.momo_statement_months ? "has-error" : ""}`}
                        value={form.momo_statement_months}
                        onChange={(event) => update("momo_statement_months", event.target.value)}
                      >
                        <option value="6">6 months (recommended)</option>
                        <option value="4">4 months</option>
                        <option value="3">3 months</option>
                        <option value="2">2 months</option>
                        <option value="1">1 month</option>
                      </select>
                      <FieldError message={errors.momo_statement_months} />
                      <p className="field-hint">Six months gives you the full score for statement history.</p>
                    </div>
                  </div>

                  <div className="field">
                    <label>MoMo statement file</label>
                    <FileField
                      id="momo_statement"
                      label="Upload your MoMo statement"
                      helper="PDF, PNG or JPG · up to 5 MB · optional in the pilot demo"
                      file={momoFile}
                      onChange={setMomoFile}
                    />
                  </div>

                  <div className="form-actions">
                    <button type="button" className="btn btn-ghost btn-lg" onClick={goBack}>
                      <ArrowLeft size={17} /> Back
                    </button>
                    <button type="button" className="btn btn-primary btn-lg" onClick={goNext}>
                      Continue to guarantor <ArrowRight size={17} />
                    </button>
                  </div>
                </section>
              )}

              {step === 3 && selectedAsset && quote && (
                <section className="form-card" aria-labelledby="step3-title">
                  <div className="form-card-head">
                    <span className="form-step-tag">Step 3 of 3</span>
                    <h2 id="step3-title">Your guarantor and review</h2>
                    <p>One person who knows you and agrees to back your application. We may contact them by WhatsApp.</p>
                  </div>

                  <div className="form-grid-2">
                    <div className="field">
                      <label htmlFor="guarantor_name">Guarantor&apos;s full name</label>
                      <input
                        id="guarantor_name"
                        className={`input ${errors.guarantor_name ? "has-error" : ""}`}
                        value={form.guarantor_name}
                        onChange={(event) => update("guarantor_name", event.target.value)}
                        placeholder="e.g. Grace Uwase"
                      />
                      <FieldError message={errors.guarantor_name} />
                    </div>
                    <div className="field">
                      <label htmlFor="guarantor_phone">Guarantor&apos;s phone number</label>
                      <input
                        id="guarantor_phone"
                        className={`input ${errors.guarantor_phone ? "has-error" : ""}`}
                        value={form.guarantor_phone}
                        onChange={(event) => update("guarantor_phone", event.target.value)}
                        placeholder="0788 990 011"
                        inputMode="tel"
                      />
                      <FieldError message={errors.guarantor_phone} />
                    </div>
                    <div className="field">
                      <label htmlFor="guarantor_relationship">How do you know them?</label>
                      <input
                        id="guarantor_relationship"
                        className={`input ${errors.guarantor_relationship ? "has-error" : ""}`}
                        value={form.guarantor_relationship}
                        onChange={(event) => update("guarantor_relationship", event.target.value)}
                        placeholder="e.g. Sister, cooperative member, neighbour"
                      />
                      <FieldError message={errors.guarantor_relationship} />
                    </div>
                  </div>

                  <label className={`check-row ${errors.guarantor_consent ? "has-error" : ""}`}>
                    <input
                      type="checkbox"
                      checked={form.guarantor_consent}
                      onChange={(event) => update("guarantor_consent", event.target.checked)}
                    />
                    <span className="check-box" aria-hidden="true">
                      <Check size={14} />
                    </span>
                    <span>
                      My guarantor agreed to back this application and knows Kora may contact them about my payments.
                    </span>
                  </label>
                  <FieldError message={errors.guarantor_consent} />

                  <div className="review-grid">
                    <div className="review-card">
                      <h3>
                        <ShieldCheck size={18} /> Hire-purchase basics
                      </h3>
                      <ul className="review-list">
                        <li>Kora keeps ownership of the tool until your final installment is paid.</li>
                        <li>
                          Your plan: <strong>{formatRwf(quote.down_payment)}</strong> today, then{" "}
                          <strong>{formatRwf(quote.installment_amount)}</strong> per {frequency === "daily" ? "day" : "week"} for{" "}
                          {quote.installment_count} payments (last payment {formatRwf(quote.last_installment_amount)}).
                        </li>
                        <li>Flat service charge: {quote.markup_pct}% ({formatRwf(quote.markup_amount)}). No hidden fees.</li>
                        <li>
                          {selectedAsset.is_digital && selectedAsset.mdm_enabled
                            ? "This digital tool can be paused after 2 days overdue and unlocks as soon as you pay."
                            : "This physical tool is backed by your MoMo score and guarantor."}
                        </li>
                      </ul>
                    </div>

                    <div className="review-score">
                      {precheckLoading ? (
                        <div className="score-loading">
                          <LoaderCircle size={22} className="spin" />
                          <span>Checking your numbers…</span>
                        </div>
                      ) : precheck ? (
                        <>
                          <ScoreGauge score={precheck.score} riskBand={precheck.risk_band} size={140} />
                          <p className={`rec-pill rec-${precheck.recommendation}`}>
                            {precheck.recommendation === "approve"
                              ? "Looks strong for the pilot rule"
                              : precheck.recommendation === "review"
                                ? "A quick manual review"
                                : "May need a smaller plan"}
                          </p>
                          <p className="score-note">{precheck.summary}</p>
                          <div className="factor-list">
                            {precheck.factors.map((factor) => (
                              <div className="factor-row" key={factor.key}>
                                <div className="factor-head">
                                  <span>{factor.label}</span>
                                  <strong>
                                    {factor.points}/{factor.max_points}
                                  </strong>
                                </div>
                                <div className="factor-bar">
                                  <span style={{ width: `${(factor.points / factor.max_points) * 100}%` }} />
                                </div>
                              </div>
                            ))}
                          </div>
                        </>
                      ) : (
                        <div className="score-loading">
                          <Info size={20} />
                          <span>Add your guarantor details to see an updated score.</span>
                        </div>
                      )}
                    </div>
                  </div>
                  <p className="fine-print">
                    The score is a pre-check only. The Kora credit team makes the final decision.
                  </p>

                  <label className={`check-row ${errors.terms_accepted ? "has-error" : ""}`}>
                    <input
                      type="checkbox"
                      checked={form.terms_accepted}
                      onChange={(event) => update("terms_accepted", event.target.checked)}
                    />
                    <span className="check-box" aria-hidden="true">
                      <Check size={14} />
                    </span>
                    <span>
                      I understand this is a hire-purchase agreement. Kora keeps ownership until my final installment,
                      and digital tools may be paused if I fall behind.
                    </span>
                  </label>
                  <FieldError message={errors.terms_accepted} />

                  <div className="form-actions">
                    <button type="button" className="btn btn-ghost btn-lg" onClick={goBack} disabled={submitting}>
                      <ArrowLeft size={17} /> Back
                    </button>
                    <button type="button" className="btn btn-primary btn-lg" onClick={submitApplication} disabled={submitting}>
                      {submitting ? <LoaderCircle size={18} className="spin" /> : <LockKeyhole size={17} />}
                      {submitting ? "Submitting…" : "Submit application"}
                    </button>
                  </div>
                  <p className="consent-note">
                    By submitting, you agree that Kora may use your details and MoMo history to assess this application
                    and contact your guarantor. We handle personal data under Rwanda&apos;s data protection law.
                  </p>
                </section>
              )}
            </div>

            <aside className="apply-aside">
              {selectedAsset && quote ? (
                <div className="plan-card">
                  <div className="plan-card-media">
                    <img src={selectedAsset.image_url} alt={selectedAsset.name} />
                  </div>
                  <div className="plan-card-body">
                    <span className="plan-card-eyebrow">Your plan</span>
                    <h3>{selectedAsset.name}</h3>
                    <p className="plan-card-dist">{selectedAsset.distributor?.name}</p>
                    <div className="plan-installment">
                      <strong>{formatRwf(quote.installment_amount)}</strong>
                      <span>/ {frequency === "daily" ? "day" : "week"}</span>
                    </div>
                    <p className="plan-count">
                      {quote.installment_count} payments over {months} months
                    </p>
                    <dl className="plan-lines">
                      <div>
                        <dt>Down payment today</dt>
                        <dd>{formatRwf(quote.down_payment)}</dd>
                      </div>
                      <div>
                        <dt>Service charge ({quote.markup_pct}%)</dt>
                        <dd>{formatRwf(quote.markup_amount)}</dd>
                      </div>
                      <div>
                        <dt>Total in installments</dt>
                        <dd>{formatRwf(quote.total_payable)}</dd>
                      </div>
                      <div className="plan-total">
                        <dt>Total cost</dt>
                        <dd>{formatRwf(quote.total_cost)}</dd>
                      </div>
                    </dl>
                    {!selectedAsset.in_stock && (
                      <p className="plan-warning">This tool is out of stock. Choose another tool in step 1.</p>
                    )}
                    <div className="plan-trust">
                      {selectedAsset.is_digital && selectedAsset.mdm_enabled ? (
                        <>
                          <LockKeyhole size={15} /> Remote lock applies if you fall 2+ days behind.
                        </>
                      ) : (
                        <>
                          <ShieldCheck size={15} /> Backed by MoMo score + guarantor.
                        </>
                      )}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="plan-card plan-card-empty">
                  <p>Select a tool to see your plan.</p>
                </div>
              )}
              <div className="aside-help">
                <strong>Need help?</strong>
                <p>
                  WhatsApp or call <a href="tel:+250788000000">0788 000 000</a> · <a href="mailto:hello@kora.rw">hello@kora.rw</a>
                </p>
              </div>
            </aside>
          </div>
        )}
      </div>
    </div>
  );
}
