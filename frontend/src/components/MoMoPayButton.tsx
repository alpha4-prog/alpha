"use client";

import { useState } from "react";
import { CheckCircle2, LoaderCircle, RefreshCw, Smartphone, XCircle } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import { formatDate, formatPhone, formatRwf } from "@/lib/formatters";
import type { Contract, Payment } from "@/lib/types";
import { Modal } from "./Modal";

type Step = "idle" | "prompt" | "success" | "error";

export function MoMoPayButton({
  contract,
  onPaid,
  className = "",
}: {
  contract: Contract;
  onPaid: (updated?: Contract) => void | Promise<void>;
  className?: string;
}) {
  const [step, setStep] = useState<Step>("idle");
  const [payment, setPayment] = useState<Payment | null>(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [outcome, setOutcome] = useState<"success" | "fail" | null>(null);
  const [wasLockedAtStart, setWasLockedAtStart] = useState(false);

  const nothingDue = contract.payable_now <= 0 || contract.status === "paid_off";
  const urgent = contract.lock_status === "locked" || contract.status === "overdue";
  const label = nothingDue
    ? "Nothing due right now"
    : contract.lock_status === "locked"
      ? `Pay ${formatRwf(contract.payable_now)} & unlock`
      : urgent
        ? `Clear ${formatRwf(contract.payable_now)} now`
        : `Pay ${formatRwf(contract.payable_now)} with MoMo`;

  async function startPayment() {
    if (nothingDue || busy) return;
    setBusy(true);
    setError(null);
    setOutcome(null);
    setPayment(null);
    setWasLockedAtStart(contract.lock_status === "locked");
    try {
      const res = await api.initiatePayment(contract.id);
      setPayment(res.payment);
      setMessage(res.message);
      if (res.payment.status === "successful") {
        setStep("success");
        await onPaid();
      } else {
        setStep("prompt");
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not start the payment. Try again.");
      setStep("error");
    } finally {
      setBusy(false);
    }
  }

  async function respond(result: "success" | "fail") {
    if (!payment || busy) return;
    setBusy(true);
    setError(null);
    setOutcome(result);
    try {
      const res = await api.simulatePayment(payment.id, result);
      setPayment(res.payment);
      if (result === "success") {
        setStep("success");
        await onPaid(res.contract);
      } else {
        setError("The payment was declined. No money moved. You can try again when ready.");
        setStep("error");
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not confirm the payment. Try again.");
      setStep("error");
    } finally {
      setBusy(false);
    }
  }

  async function refreshLivePayment() {
    if (!payment || busy) return;
    setBusy(true);
    setError(null);
    try {
      const res = await api.getPayment(payment.id);
      setPayment(res.payment);
      if (res.payment.status === "successful") {
        setStep("success");
        await onPaid();
      } else if (res.payment.status === "failed") {
        setError("The mobile money payment failed. No money moved. Start a new payment to try again.");
        setStep("error");
      } else {
        setMessage("Still waiting for MoMo confirmation. Approve the prompt on your phone, then check again.");
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not check the payment status.");
    } finally {
      setBusy(false);
    }
  }

  async function closeModal() {
    if (busy) return;
    if (step === "prompt" && payment && payment.status === "pending" && payment.simulated) {
      try {
        await api.simulatePayment(payment.id, "fail");
      } catch {
        // The request expires automatically after 15 minutes if this fails.
      }
    }
    setStep("idle");
    setPayment(null);
    setError(null);
    setOutcome(null);
    setMessage("");
  }

  return (
    <>
      <button
        type="button"
        className={`btn ${urgent ? "btn-primary" : "btn-dark"} btn-lg momo-btn ${className}`}
        onClick={startPayment}
        disabled={nothingDue || busy}
      >
        {busy && step === "idle" ? <LoaderCircle size={18} className="spin" /> : <Smartphone size={18} />}
        {label}
      </button>

      <Modal
        open={step !== "idle"}
        onClose={closeModal}
        eyebrow="MoMo collection"
        title={step === "success" ? "Payment received" : step === "error" ? "Payment not completed" : "Approve on your phone"}
      >
        {step === "prompt" && payment && (
          <div className="pay-modal">
            <div className="pay-amount-block">
              <span>Amount to collect</span>
              <strong>{formatRwf(payment.amount)}</strong>
              <p>
                {contract.asset.name} · {contract.contract_ref}
              </p>
            </div>
            <div className="pay-to">
              <Smartphone size={18} />
              <div>
                <span>Mobile money prompt sent to</span>
                <strong>{formatPhone(payment.phone)}</strong>
              </div>
            </div>

            {payment.simulated ? (
              <>
                <div className="demo-note">
                  <strong>Demo mode.</strong> No real money moves. Choose how the customer responds to the MoMo prompt.
                </div>
                <div className="pay-actions">
                  <button className="btn btn-primary btn-lg" type="button" disabled={busy} onClick={() => respond("success")}>
                    {busy && outcome === "success" ? <LoaderCircle size={18} className="spin" /> : <CheckCircle2 size={18} />}
                    Approve payment
                  </button>
                  <button className="btn btn-ghost" type="button" disabled={busy} onClick={() => respond("fail")}>
                    Decline
                  </button>
                </div>
              </>
            ) : (
              <>
                <p className="pay-instruction">{message || "Approve the prompt on your phone."}</p>
                <div className="pay-actions">
                  <button className="btn btn-primary btn-lg" type="button" disabled={busy} onClick={refreshLivePayment}>
                    {busy ? <LoaderCircle size={18} className="spin" /> : <RefreshCw size={17} />}
                    I have approved — check status
                  </button>
                  <button className="btn btn-ghost" type="button" disabled={busy} onClick={closeModal}>
                    Cancel
                  </button>
                </div>
              </>
            )}
            <p className="pay-ref">Reference {payment.payment_ref}</p>
          </div>
        )}

        {step === "success" && payment && (
          <div className="pay-modal">
            <div className="pay-result-icon is-success">
              <CheckCircle2 size={34} />
            </div>
            <div className="pay-amount-block is-center">
              <span>Paid</span>
              <strong>{formatRwf(payment.amount)}</strong>
              <p>Reference {payment.payment_ref}</p>
            </div>
            <div className="pay-result-notes">
              {wasLockedAtStart && contract.lock_status !== "locked" && (
                <p className="pay-unlock-note">
                  <CheckCircle2 size={16} /> Device unlocked. Your {contract.asset.name} is ready to use.
                </p>
              )}
              {contract.status === "paid_off" ? (
                <p>Final installment cleared. You now own your {contract.asset.name}.</p>
              ) : (
                <p>
                  New balance: <strong>{formatRwf(contract.balance_remaining)}</strong>
                  {contract.next_due_date ? ` · Next due ${formatDate(contract.next_due_date)}` : ""}
                </p>
              )}
            </div>
            <button className="btn btn-dark btn-lg btn-block" type="button" onClick={closeModal}>
              Done
            </button>
          </div>
        )}

        {step === "error" && (
          <div className="pay-modal">
            <div className="pay-result-icon is-error">
              <XCircle size={34} />
            </div>
            <p className="form-error">{error ?? "The payment could not be completed."}</p>
            <div className="pay-actions">
              <button
                className="btn btn-dark"
                type="button"
                onClick={() => {
                  setStep("idle");
                  setPayment(null);
                  setError(null);
                }}
              >
                Close
              </button>
            </div>
          </div>
        )}
      </Modal>
    </>
  );
}
