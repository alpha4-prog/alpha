#!/usr/bin/env python3
"""Build docs/finance/unit-economics.xlsx — Kora 12-month RWF model.

Sheets:
  1. Read me          — purpose, structure, how to use the model
  2. Assumptions      — every input in RWF / % (edit the gold cells)
  3. Unit economics   — per-asset P&L with live formulas (pilot-funded vs scale-funded)
  4. 12-Month cashflow— month-by-month cohort engine (values), totals and P&L view via formulas
  5. Sensitivity      — contribution per asset grid + 12-month downside scenarios
  6. Pilot KPIs       — targets, measurement and data source

Run:  backend/.venv/bin/python scripts/build_finance_model.py
Requires openpyxl. Figures are intentionally conservative and rounded; this is a
planning model for a pilot, not an audited forecast.
"""

from __future__ import annotations

from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "finance" / "unit-economics.xlsx"

# Brand colours
GREEN = "173F35"
GREEN_MID = "22594B"
GOLD = "E8A33D"
GOLD_LIGHT = "FBEFD9"
CREAM = "FAF6EE"
CREAM_DARK = "F2ECDF"
INK = "15221E"
MUTED = "6B7873"
RED = "B8432F"
WHITE = "FFFFFF"

THIN = Side(style="thin", color="D9D3C6")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)

FONT = "Calibri"
RWF = '#,##0;[Red](#,##0);"–"'
RWF_2 = '#,##0.00;[Red](#,##0.00);"–"'
PCT = '0.0%'
PCT_2 = '0.00%'
NUM = '#,##0;[Red](#,##0);"–"'


def title(ws, cell: str, text: str, size: int = 18) -> None:
    c = ws[cell]
    c.value = text
    c.font = Font(name=FONT, size=size, bold=True, color=GREEN)
    c.alignment = Alignment(vertical="center")


def subtitle(ws, cell: str, text: str) -> None:
    c = ws[cell]
    c.value = text
    c.font = Font(name=FONT, size=10, italic=True, color=MUTED)
    c.alignment = Alignment(vertical="center")


def section(ws, row: int, first_col: int, last_col: int, text: str) -> None:
    for col in range(first_col, last_col + 1):
        cell = ws.cell(row=row, column=col)
        cell.fill = PatternFill("solid", fgColor=GREEN)
        cell.font = Font(name=FONT, size=10, bold=True, color=WHITE)
    ws.cell(row=row, column=first_col).value = text
    ws.cell(row=row, column=first_col).alignment = Alignment(vertical="center")
    ws.row_dimensions[row].height = 20


def table_header(ws, row: int, first_col: int, labels: list[str], fill: str = GREEN_MID) -> None:
    for i, label in enumerate(labels):
        cell = ws.cell(row=row, column=first_col + i, value=label)
        cell.fill = PatternFill("solid", fgColor=fill)
        cell.font = Font(name=FONT, size=9, bold=True, color=WHITE)
        cell.alignment = Alignment(horizontal="center" if i > 0 else "left", vertical="center", wrap_text=True)
        cell.border = BORDER
    ws.row_dimensions[row].height = 28


def input_cell(ws, cell: str, value, fmt: str) -> None:
    c = ws[cell]
    c.value = value
    c.number_format = fmt
    c.fill = PatternFill("solid", fgColor=GOLD_LIGHT)
    c.font = Font(name=FONT, size=11, bold=True, color=INK)
    c.border = BORDER
    c.alignment = Alignment(horizontal="right")


def calc_cell(ws, cell: str, formula, fmt: str, bold: bool = False) -> None:
    c = ws[cell]
    c.value = formula
    c.number_format = fmt
    c.font = Font(name=FONT, size=11, bold=bold, color=GREEN if bold else INK)
    c.border = BORDER
    c.alignment = Alignment(horizontal="right")


# ---------------------------------------------------------------------------
# Model engine (kept in Python so the cohort maths is transparent and testable)
# ---------------------------------------------------------------------------
ASSUMPTIONS = {
    "cash_price": 620_000,
    "down_pct": 0.15,
    "term_months": 9,
    "service_charge_pct": 0.16,
    "commission_pct": 0.075,
    "payment_fee_pct": 0.015,
    "ecl_pct": 0.025,
    "cac": 20_000,
    "cof_scale": 0.16,
    "cof_pilot": 0.0,
    "pilot_pool": 3_000_000,
    "operating_grant": 4_500_000,
    "series_a": 20_000_000,
    "opex_early": 750_000,
    "opex_late": 1_550_000,
    "min_cash": 300_000,
}
CAPS = {1: 4, 2: 4, 3: 4, 4: 4, 5: 4, 6: 6, 7: 10, 8: 12, 9: 12, 10: 12, 11: 12, 12: 12}


def unit(p):
    down = p["cash_price"] * p["down_pct"]
    financed = p["cash_price"] - down
    service = financed * p["service_charge_pct"]
    total = financed + service
    return {
        "down": down,
        "financed": financed,
        "service": service,
        "total_payable": total,
        "total_collected": down + total,
        "commission": p["cash_price"] * p["commission_pct"],
        "wholesale": p["cash_price"] * (1 - p["commission_pct"]),
        "gross_revenue": service + p["cash_price"] * p["commission_pct"],
        "fees": p["payment_fee_pct"] * (down + total),
        "ecl": p["ecl_pct"] * total,
        "cac": p["cac"],
        "net_cash_out": p["cash_price"] * (1 - p["commission_pct"]) - down + p["payment_fee_pct"] * down + p["cac"],
        "monthly_collection": total / p["term_months"] * (1 - p["ecl_pct"]),
    }


def simulate(p=None, caps=None, ecl_pct=None, opex_scale=1.0, capital_scale=1.0, label="Base"):
    """12-month cohort engine. Returns monthly rows and summary."""
    p = dict(ASSUMPTIONS if p is None else p)
    if ecl_pct is not None:
        p["ecl_pct"] = ecl_pct
    caps = dict(CAPS if caps is None else caps)
    u = unit(p)
    cash = 0.0
    cohorts: list[dict] = []
    rows: list[dict] = []
    for m in range(1, 13):
        opex = (p["opex_early"] if m <= 6 else p["opex_late"]) * opex_scale
        capital_in = 0.0
        if m == 1:
            # capital_scale models a delayed/lost month-6 raise only; the pilot pool and
            # the month-1 operating grant always come in.
            capital_in += p["pilot_pool"] + p["operating_grant"]
        if m == 6:
            capital_in += p["series_a"] * capital_scale
        cash += capital_in

        # Collections from active cohorts (straight-line monthly collections for term months).
        installment_collections = sum(
            c["monthly"] for c in cohorts if 0 < m - c["m"] < p["term_months"]
        )
        # Service charge earned pro-rata for active cohorts.
        service_earned = sum(
            c["service"] / p["term_months"] for c in cohorts if 0 < m - c["m"] <= p["term_months"]
        )
        if m == 1:
            # Cohorts financed this month start collecting/earning from the following month's
            # figures only in this conservative engine; first collections in month 2.
            pass

        fees = p["payment_fee_pct"] * installment_collections
        cash += installment_collections - fees - opex

        affordable = int(max(0.0, cash - p["min_cash"]) // u["net_cash_out"])
        new_assets = max(0, min(caps.get(m, 4), affordable))
        down_collected = new_assets * u["down"]
        fees_down = p["payment_fee_pct"] * down_collected
        wholesale_paid = new_assets * u["wholesale"]
        cac_paid = new_assets * u["cac"]
        cash += down_collected - fees_down - wholesale_paid - cac_paid

        cohorts.append(
            {
                "m": m,
                "n": new_assets,
                "monthly": new_assets * u["monthly_collection"],
                "service": new_assets * u["service"],
            }
        )
        commission_earned = new_assets * u["commission"]
        ecl_provision = new_assets * p["ecl_pct"] * u["total_payable"]
        revenue = service_earned + commission_earned
        opex_total = opex
        op_result = revenue - fees - fees_down - ecl_provision - cac_paid - opex_total

        rows.append(
            {
                "month": m,
                "new_assets": new_assets,
                "cash_price_new": new_assets * p["cash_price"],
                "down": down_collected,
                "installments": installment_collections,
                "fees": fees + fees_down,
                "wholesale": wholesale_paid,
                "cac": cac_paid,
                "opex": opex_total,
                "capital": capital_in,
                "net_cash": (down_collected + installment_collections + capital_in)
                - (fees + fees_down + wholesale_paid + cac_paid + opex_total),
                "closing_cash": cash,
                "service_earned": service_earned,
                "commission": commission_earned,
                "revenue": revenue,
                "ecl": ecl_provision,
                "op_result": op_result,
            }
        )

    # Portfolio outstanding at end of month 12 (straight-line principal + service).
    outstanding = 0.0
    for c in cohorts:
        remaining_months = p["term_months"] - min(p["term_months"], 12 - c["m"])
        if remaining_months > 0:
            outstanding += c["n"] * (u["total_payable"] / p["term_months"]) * remaining_months
    summary = {
        "label": label,
        "assets": sum(r["new_assets"] for r in rows),
        "cash_price_new": sum(r["cash_price_new"] for r in rows),
        "down": sum(r["down"] for r in rows),
        "installments": sum(r["installments"] for r in rows),
        "collections": sum(r["down"] + r["installments"] for r in rows),
        "fees": sum(r["fees"] for r in rows),
        "wholesale": sum(r["wholesale"] for r in rows),
        "cac": sum(r["cac"] for r in rows),
        "opex": sum(r["opex"] for r in rows),
        "capital": sum(r["capital"] for r in rows),
        "closing_cash": rows[-1]["closing_cash"],
        "min_cash": min(r["closing_cash"] for r in rows),
        "revenue": sum(r["revenue"] for r in rows),
        "ecl": sum(r["ecl"] for r in rows),
        "op_result": sum(r["op_result"] for r in rows),
        "outstanding": outstanding,
        "ecl_pct": p["ecl_pct"],
    }
    return rows, summary


# ---------------------------------------------------------------------------
# Workbook
# ---------------------------------------------------------------------------
def build() -> None:
    wb = Workbook()
    base = ASSUMPTIONS
    u = unit(base)

    # ======================= 1. Read me ====================================
    ws = wb.active
    ws.title = "Read me"
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 3
    ws.column_dimensions["B"].width = 30
    ws.column_dimensions["C"].width = 100
    title(ws, "B2", "Kora — Unit Economics & 12-Month Cashflow (RWF)", 20)
    subtitle(ws, "B3", "Hire-purchase for productive assets · Kigali pilot · planning model, December 2026")

    section(ws, 5, 2, 3, "What this model answers")
    notes = [
        ("Unit economics", "What does one financed asset earn after collection fees, expected credit loss, field cost and cost of funds?"),
        ("12-month cashflow", "How much capital does the pilot and the first scale-up year need, and when is it consumed?"),
        ("Sensitivity", "How sensitive is the contribution to defaults and the cost of money?"),
        ("Pilot KPIs", "What must be true at the end of the pilot (30 days / first 5–10 assets) to earn the right to raise and scale?"),
    ]
    r = 6
    for label, text in notes:
        ws.cell(row=r, column=2, value=label).font = Font(name=FONT, size=10, bold=True, color=GREEN)
        c = ws.cell(row=r, column=3, value=text)
        c.font = Font(name=FONT, size=10, color=INK)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[r].height = 30
        r += 1

    section(ws, 11, 2, 3, "How to read and use it")
    guide = [
        "Gold cells on the Assumptions sheet are the inputs. Everything else is a formula or an engine output.",
        "The 12-month cashflow is built by a transparent cohort engine: each month's new assets are limited by the cash available above a RWF buffer, then each cohort collects its total payable in equal monthly amounts over the term, net of expected credit loss.",
        "Cash flow and accounting profit differ: the service charge is collected over the term, so the model shows both a cash view and an accrual P&L view.",
        "The financing pool is ring-fenced from operating costs. Month 1 assumes the RWF 3.0M pilot pool plus a RWF 4.5M operating grant; month 6 assumes a RWF 20M seed/SAFI raise to scale to 12 assets per month.",
        "Assumptions are deliberately conservative and rounded. Replace the gold cells with signed distributor prices and real pilot results as they arrive.",
        "Generated by scripts/build_finance_model.py — edit the inputs or the engine and re-run to rebuild this workbook.",
    ]
    r = 12
    for i, text in enumerate(guide, 1):
        ws.cell(row=r, column=2, value=f"{i}.").alignment = Alignment(horizontal="right", vertical="top")
        ws.cell(row=r, column=2).font = Font(name=FONT, size=10, bold=True, color=GOLD)
        c = ws.cell(row=r, column=3, value=text)
        c.font = Font(name=FONT, size=10, color=INK)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.row_dimensions[r].height = 30
        r += 1

    section(ws, 19, 2, 3, "Key outputs (base case)")
    _, s = simulate()
    outputs = [
        ("Average asset cash price", base["cash_price"], RWF),
        ("Revenue per asset (service charge + distributor commission)", u["gross_revenue"], RWF),
        ("Contribution per asset — pilot funding (0% cost of funds)", u["gross_revenue"] - u["fees"] - u["ecl"] - u["cac"], RWF),
        ("Contribution per asset — scale funding (16% p.a. cost of funds)", u["gross_revenue"] - u["fees"] - u["ecl"] - u["cac"] - u["financed"] / 2 * base["cof_scale"] * base["term_months"] / 12, RWF),
        ("Assets financed in 12 months (base case)", s["assets"], NUM),
        ("Capital in during the 12 months (pool + grant + seed)", s["capital"], RWF),
        ("Cash collected from customers in the 12 months", s["collections"], RWF),
        ("Operating result for the 12 months (accrual, after opex)", s["op_result"], RWF),
        ("Closing cash at month 12 (incl. RWF 300k buffer)", s["closing_cash"], RWF),
        ("Portfolio outstanding at month 12", s["outstanding"], RWF),
    ]
    r = 20
    for label, value, fmt in outputs:
        lc = ws.cell(row=r, column=2, value=label)
        lc.font = Font(name=FONT, size=10, color=INK)
        lc.alignment = Alignment(wrap_text=True, vertical="center")
        vc = ws.cell(row=r, column=3, value=value)
        vc.number_format = fmt
        vc.font = Font(name=FONT, size=11, bold=True, color=GREEN)
        vc.alignment = Alignment(horizontal="left")
        ws.row_dimensions[r].height = 18
        r += 1

    section(ws, 31, 2, 3, "Colour key & disclaimer")
    legend = [
        ("Input", "Gold cell — edit on the Assumptions sheet"),
        ("Formula", "White cell — calculated"),
        ("Header", "Green band — section or table title"),
    ]
    r = 32
    for label, text in legend:
        c = ws.cell(row=r, column=2, value=label)
        c.fill = PatternFill("solid", fgColor=GOLD_LIGHT if label == "Input" else CREAM_DARK if label == "Header" else WHITE)
        c.font = Font(name=FONT, size=10, bold=True, color=INK)
        c.border = BORDER
        ws.cell(row=r, column=3, value=text).font = Font(name=FONT, size=10, color=INK)
        r += 1
    c = ws.cell(row=37, column=2, value="Disclaimer")
    c.font = Font(name=FONT, size=10, bold=True, color=RED)
    c = ws.cell(row=37, column=3, value="Planning estimates for the Kora pilot, not an audited forecast or an offer of securities. Validate prices, demand, default experience and the legal structure before committing capital.")
    c.font = Font(name=FONT, size=10, color=MUTED)
    c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[37].height = 30

    # ======================= 2. Assumptions ================================
    ws = wb.create_sheet("Assumptions")
    ws.sheet_view.showGridLines = False
    widths = {"A": 44, "B": 16, "C": 14, "D": 62}
    for col, w in widths.items():
        ws.column_dimensions[col].width = w
    title(ws, "A1", "Assumptions — edit the gold cells", 18)
    subtitle(ws, "A2", "All amounts in RWF unless stated. Base case blends the pilot catalogue (RWF 320k blender to RWF 1.45M e-moto).")
    note = ws.cell(row=3, column=1, value="Live formulas: Unit economics and the Sensitivity grid update from these gold cells. Engine inputs (marked below) feed the 12-Month cashflow values and scenario table — re-run scripts/build_finance_model.py after changing them.")
    note.font = Font(name=FONT, size=9, italic=True, color=MUTED)
    note.alignment = Alignment(wrap_text=True, vertical="center")
    table_header(ws, 4, 1, ["Input", "Value", "Unit", "Note / source"])

    def arow(row: int, label: str, value, fmt: str, unit_label: str, note: str, inp: bool = True) -> None:
        ws.cell(row=row, column=1, value=label).font = Font(name=FONT, size=10, color=INK)
        ws.cell(row=row, column=1).border = BORDER
        ws.cell(row=row, column=3, value=unit_label).font = Font(name=FONT, size=10, color=MUTED)
        ws.cell(row=row, column=3).border = BORDER
        ws.cell(row=row, column=4, value=note).font = Font(name=FONT, size=9, color=MUTED)
        ws.cell(row=row, column=4).alignment = Alignment(wrap_text=True, vertical="center")
        ws.cell(row=row, column=4).border = BORDER
        if inp:
            input_cell(ws, f"B{row}", value, fmt)
        else:
            calc_cell(ws, f"B{row}", value, fmt, bold=True)

    section(ws, 5, 1, 4, "Product & pricing")
    arow(6, "Average asset cash price", base["cash_price"], RWF, "RWF", "Weighted mix of pilot catalogue; RWF 320k blender / RWF 450k smartphone / RWF 1.45M e-moto")
    arow(7, "Average down payment", base["down_pct"], PCT, "% of cash", "Contract band is 10–20%; default 15%")
    arow(8, "Average term", base["term_months"], '0', "months", "Terms offered: 6, 9, 12 months; default 9")
    arow(9, "Flat service charge (9-month term)", base["service_charge_pct"], PCT, "% of financed", "12% (6m) / 16% (9m) / 20% (12m) on the amount financed")
    arow(10, "Distributor commission", base["commission_pct"], PCT, "% of cash price", "5–10% of every asset sold through Kora, set off against wholesale price")

    section(ws, 12, 1, 4, "Risk & direct costs")
    arow(13, "Payment collection fee", base["payment_fee_pct"], PCT, "% of collected", "Mobile money / Paypack collection cost on down payment and instalments")
    arow(14, "Expected net credit loss", base["ecl_pct"], PCT, "% of instalments", "Net of recovery, repo and lock unlock. Pilot target ≤ 2.5%; test 1–6% on Sensitivity")
    arow(15, "Field onboarding cost (CAC)", base["cac"], RWF, "RWF / asset", "Agent visit, airtime, ID copies, follow-up before release")
    arow(16, "Cost of funds — scale", base["cof_scale"], PCT, "% p.a.", "Working-capital facility / SACCO–MFI partner line once the pilot pool is recycled")
    arow(17, "Cost of funds — pilot pool", base["cof_pilot"], PCT, "% p.a.", "Pilot pool from grant / founders; no interest cost in the pilot")

    section(ws, 19, 1, 4, "Pilot-year plan (12 months from launch)")
    arow(20, "Pilot asset pool (month 1)", base["pilot_pool"], RWF, "RWF", "Funds the first 5–10 assets (RWF 1.5M–3.0M target). Engine input.")
    arow(21, "Operating grant (month 1)", base["operating_grant"], RWF, "RWF", "Covers early operating costs separately from the asset pool. Engine input.")
    arow(22, "Seed / SAFI raise (month 6)", base["series_a"], RWF, "RWF", "Assumed raise after pilot evidence: 20M for portfolio growth and team. Engine input.")
    arow(23, "Monthly opex, months 1–6", base["opex_early"], RWF, "RWF / month", "Founder-led: field officer, transport, airtime, hosting, legal/registration. Engine input.")
    arow(24, "Monthly opex, months 7–12", base["opex_late"], RWF, "RWF / month", "Adds collections officer, customer support, tech/WhatsApp, audit. Engine input.")
    arow(25, "Minimum cash buffer", base["min_cash"], RWF, "RWF", "Never deploy below this level. Engine input.")

    section(ws, 27, 1, 4, "Demand cap — new assets per month")
    arow(28, "Months 1–5", 4, NUM, "assets / month", "Pilot pace: 5–10 assets on the RWF 3M pool, 1 distributor. Engine input.")
    arow(29, "Month 6", 6, NUM, "assets / month", "Second distributor MoU; more stock. Engine input.")
    arow(30, "Months 7–12", 12, NUM, "assets / month", "Scale phase after seed raise; capped by cash available in the engine. Engine input.")

    section(ws, 32, 1, 4, "Computed per asset (do not edit)")
    arow(33, "Down payment", "=B6*B7", RWF, "RWF", "Cash price × down payment %", inp=False)
    arow(34, "Amount financed", "=B6-B33", RWF, "RWF", "Cash price − down payment", inp=False)
    arow(35, "Flat service charge (RWF)", "=B34*B9", RWF, "RWF", "Amount financed × service charge %", inp=False)
    arow(36, "Total payable in instalments", "=B34+B35", RWF, "RWF", "Financed + service charge", inp=False)
    arow(37, "Total collected including down payment", "=B33+B36", RWF, "RWF", "Down payment + all instalments", inp=False)
    arow(38, "Wholesale price paid to distributor", "=B6*(1-B10)", RWF, "RWF", "Cash price less distributor commission", inp=False)
    arow(39, "Net cash out per asset at onboarding", "=B38-B33+B13*B33+B15", RWF, "RWF", "Wholesale − down payment + fee on down + CAC", inp=False)
    arow(40, "Monthly instalment collection per asset (net of ECL)", "=B36/B8*(1-B14)", RWF, "RWF", "Total payable ÷ term × (1 − expected loss)", inp=False)
    arow(41, "Average outstanding balance (straight-line)", "=B34/2", RWF, "RWF", "Used for the cost-of-funds charge", inp=False)
    arow(42, "Monthly equivalent payment (customer)", "=B36/B8", RWF, "RWF", "What the customer pays per month on average", inp=False)

    ws.freeze_panes = "A5"

    # ======================= 3. Unit economics ==============================
    ws = wb.create_sheet("Unit economics")
    ws.sheet_view.showGridLines = False
    for col, w in {"A": 46, "B": 18, "C": 18, "D": 58}.items():
        ws.column_dimensions[col].width = w
    title(ws, "A1", "Unit economics — one financed asset (RWF)", 18)
    subtitle(ws, "A2", "Base case: RWF 620,000 asset, 15% down, 9 months, 16% flat service charge, 7.5% distributor commission.")
    table_header(ws, 4, 1, ["Line item", "Pilot-funded", "Scale-funded", "Notes"])
    A = "Assumptions!"

    def urow(row: int, label: str, pilot, scale, fmt: str, note: str, bold: bool = False, kind: str = "calc") -> None:
        lc = ws.cell(row=row, column=1, value=label)
        lc.font = Font(name=FONT, size=10, bold=bold, color=GREEN if bold else INK)
        lc.border = BORDER
        lc.alignment = Alignment(wrap_text=True, vertical="center")
        for col, val in ((2, pilot), (3, scale)):
            c = ws.cell(row=row, column=col)
            c.value = val
            c.number_format = fmt
            c.border = BORDER
            c.font = Font(name=FONT, size=10 if not bold else 11, bold=bold, color=GREEN if bold else INK)
            c.alignment = Alignment(horizontal="right")
            if kind == "pct":
                c.number_format = fmt
        nc = ws.cell(row=row, column=4, value=note)
        nc.font = Font(name=FONT, size=9, color=MUTED)
        nc.border = BORDER
        nc.alignment = Alignment(wrap_text=True, vertical="center")

    section(ws, 5, 1, 4, "Revenue")
    urow(6, "Cash price of the asset", f"={A}B6", f"={A}B6", RWF, "Assumptions · average cash price")
    urow(7, "Down payment received today", f"={A}B33", f"={A}B33", RWF, "Cash price × 15%")
    urow(8, "Amount financed", f"={A}B34", f"={A}B34", RWF, "Cash price − down payment")
    urow(9, "Service charge income (flat)", f"={A}B35", f"={A}B35", RWF, "16% × amount financed; fixed in RWF from day one")
    urow(10, "Distributor commission income", f"={A}B6*{A}B10", f"={A}B6*{A}B10", RWF, "7.5% of cash price, set off against the wholesale payment")
    urow(11, "Gross revenue per asset", "=B9+B10", "=C9+C10", RWF, "Service charge + distributor commission", bold=True)

    section(ws, 13, 1, 4, "Direct costs")
    urow(14, "Payment collection fees", f"={A}B13*({A}B33+{A}B36)", f"={A}B13*({A}B33+{A}B36)", RWF, "1.5% of down payment + all instalments collected")
    urow(15, "Expected net credit loss", f"={A}B14*{A}B36", f"={A}B14*{A}B36", RWF, "2.5% of total instalments, net of recovery and device/asset recovery")
    urow(16, "Cost of funds", "=0", f"={A}B16*{A}B41*{A}B8/12", RWF, "Scale only: 16% p.a. × average outstanding × 9/12; pilot pool is grant-funded")
    urow(17, "Field onboarding cost (CAC)", f"={A}B15", f"={A}B15", RWF, "RWF 20,000 per financed asset")
    urow(18, "Total direct costs", "=SUM(B14:B17)", "=SUM(C14:C17)", RWF, "", bold=True)

    section(ws, 20, 1, 4, "Result per asset")
    urow(21, "Contribution per asset", "=B11-B18", "=C11-C18", RWF, "Gross revenue − direct costs, before fixed operating expenses", bold=True)
    urow(22, "Contribution margin (% of gross revenue)", "=B21/B11", "=C21/C11", PCT, "Share of revenue kept after direct costs", kind="pct")
    urow(23, "Revenue yield on amount financed", f"=B11/{A}B34", f"=C11/{A}B34", PCT, "Gross revenue over 9 months as % of the amount financed", kind="pct")
    urow(24, "Annualised revenue yield on amount financed", f"=B23*12/{A}B8", f"=C23*12/{A}B8", PCT, "× 12 / term (simple annualisation)", kind="pct")
    urow(25, "Assets per month needed to cover RWF 1.55M opex", f"={A}B24/B21", f"={A}B24/C21", '0.0', "Fixed opex from month 7 divided by contribution per asset — shown before any repeat financing", kind="num")
    urow(26, "Cash break-even: months to recycle one asset", f"={A}B39/{A}B40", f"={A}B39/{A}B40", '0.0', "Net cash out at onboarding ÷ monthly instalment collection (simple, undiscounted)")

    ws.cell(row=28, column=1, value="Reading the result").font = Font(name=FONT, size=10, bold=True, color=GREEN)
    for i, text in enumerate(
        [
            "The pilot is funded by a grant-backed pool, so the pilot-funded column carries no cost of funds. The scale column uses a 16% p.a. facility and is the number that matters for the seed raise.",
            "Revenue is earned over 9 months while cash goes out at onboarding, so working capital (not unit profitability) is the binding constraint in year one. See the 12-Month cashflow sheet.",
            "Every 1 percentage point of net credit loss costs about RWF 6,113 per asset (1% × RWF 611,320 total instalments). The Sensitivity sheet shows the full grid.",
            "Physical assets rely on cashflow scoring, guarantor and community follow-up; digital assets also have remote lock. Expected loss can be lower for digital assets once unlock rates are proven.",
        ],
        start=29,
    ):
        c = ws.cell(row=i, column=1, value="• " + text)
        c.font = Font(name=FONT, size=10, color=INK)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(start_row=i, start_column=1, end_row=i, end_column=4)
        ws.row_dimensions[i].height = 28
    ws.freeze_panes = "A5"

    # ======================= 4. 12-month cashflow ==========================
    rows, s = simulate()
    ws = wb.create_sheet("12-Month cashflow")
    ws.sheet_view.showGridLines = False
    cols = [
        ("A", 14, "Month"),
        ("B", 11, "New assets"),
        ("C", 14, "Cash price of new assets"),
        ("D", 13, "Down payments"),
        ("E", 14, "Instalment collections"),
        ("F", 12, "Payment fees"),
        ("G", 14, "Wholesale paid"),
        ("H", 12, "Field cost"),
        ("I", 13, "Opex"),
        ("J", 14, "Capital in"),
        ("K", 14, "Net cash flow"),
        ("L", 14, "Closing cash"),
        ("M", 14, "Service charge earned"),
        ("N", 13, "Commission"),
        ("O", 13, "ECL provision"),
        ("P", 14, "Operating result"),
    ]
    for col, w, _ in cols:
        ws.column_dimensions[col].width = w
    title(ws, "A1", "12-month cashflow — pilot then first scale-up year (RWF)", 18)
    subtitle(ws, "A2", "Cohort engine: new assets limited by available cash above the RWF 300k buffer, demand caps and capital injections (month 1 and month 6).")

    kpi_labels = [
        ("Assets financed (12 months)", s["assets"], NUM),
        ("Cash collected from customers", s["collections"], RWF),
        ("Capital in (pool + grant + seed)", s["capital"], RWF),
        ("Closing cash (month 12)", s["closing_cash"], RWF),
        ("Operating result (accrual, after opex)", s["op_result"], RWF),
        ("Portfolio outstanding at month 12", s["outstanding"], RWF),
    ]
    for i, (label, value, fmt) in enumerate(kpi_labels):
        col = 1 + i * 2
        lc = ws.cell(row=4, column=col, value=label)
        lc.font = Font(name=FONT, size=8, bold=True, color=MUTED)
        lc.alignment = Alignment(wrap_text=True, vertical="bottom")
        vc = ws.cell(row=5, column=col, value=value)
        vc.number_format = fmt
        vc.font = Font(name=FONT, size=14, bold=True, color=GREEN)
        ws.merge_cells(start_row=4, start_column=col, end_row=4, end_column=col + 1)
        ws.row_dimensions[4].height = 24
    ws.row_dimensions[5].height = 22

    hr = 7
    for col, _, label in cols:
        cell = ws[f"{col}{hr}"]
        cell.value = label
        cell.fill = PatternFill("solid", fgColor=GREEN_MID)
        cell.font = Font(name=FONT, size=8, bold=True, color=WHITE)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER
    ws.row_dimensions[hr].height = 34

    start = hr + 1
    for i, row in enumerate(rows):
        r = start + i
        ws.cell(row=r, column=1, value=f"Month {row['month']}").font = Font(name=FONT, size=10, bold=True, color=INK)
        vals = [
            row["new_assets"],
            row["cash_price_new"],
            row["down"],
            row["installments"],
            row["fees"],
            row["wholesale"],
            row["cac"],
            row["opex"],
            row["capital"],
            f"=D{r}+E{r}+J{r}-F{r}-G{r}-H{r}-I{r}",
            f"=L{r-1}+K{r}" if i > 0 else f"=K{r}",
            row["service_earned"],
            row["commission"],
            row["ecl"],
            f"=M{r}+N{r}-F{r}-O{r}-H{r}-I{r}",
        ]
        for j, v in enumerate(vals):
            c = ws.cell(row=r, column=2 + j, value=v)
            c.number_format = NUM if j == 0 else RWF
            c.font = Font(name=FONT, size=10, color=INK)
            c.border = BORDER
            if j in (9, 10, 11, 15):
                c.fill = PatternFill("solid", fgColor=CREAM)
        ws.cell(row=r, column=1).border = BORDER

    total_row = start + len(rows)
    ws.cell(row=total_row, column=1, value="Total / closing").font = Font(name=FONT, size=10, bold=True, color=GREEN)
    totals = {
        2: f"=SUM(B{start}:B{total_row-1})",
        3: f"=SUM(C{start}:C{total_row-1})",
        4: f"=SUM(D{start}:D{total_row-1})",
        5: f"=SUM(E{start}:E{total_row-1})",
        6: f"=SUM(F{start}:F{total_row-1})",
        7: f"=SUM(G{start}:G{total_row-1})",
        8: f"=SUM(H{start}:H{total_row-1})",
        9: f"=SUM(I{start}:I{total_row-1})",
        10: f"=SUM(J{start}:J{total_row-1})",
        11: f"=SUM(K{start}:K{total_row-1})",
        12: f"=L{total_row-1}",
        13: f"=SUM(M{start}:M{total_row-1})",
        14: f"=SUM(N{start}:N{total_row-1})",
        15: f"=SUM(O{start}:O{total_row-1})",
        16: f"=SUM(P{start}:P{total_row-1})",
    }
    for col, formula in totals.items():
        c = ws.cell(row=total_row, column=col, value=formula)
        c.number_format = NUM if col == 2 else RWF
        c.font = Font(name=FONT, size=10, bold=True, color=GREEN)
        c.fill = PatternFill("solid", fgColor=GOLD_LIGHT)
        c.border = BORDER
    ws.cell(row=total_row, column=1).fill = PatternFill("solid", fgColor=GOLD_LIGHT)
    ws.cell(row=total_row, column=1).border = BORDER

    note_r = total_row + 2
    notes = [
        "Cash flow columns: down payments and instalment collections are customer cash; capital in is the pilot pool, operating grant (month 1) and seed/SAFI raise (month 6); wholesale paid is the cash price less the 7.5% distributor commission.",
        "The engine starts instalment collections and service-charge recognition in the month after financing to stay conservative on timing.",
        "Operating result (accrual) = service charge earned pro-rata + distributor commission on new assets − payment fees − expected credit loss provision − field cost − opex. It is negative in the pilot months because fixed costs run ahead of the portfolio.",
        "The base case assumes the month-6 raise happens on schedule. Without it, growth stops in month 6 and the pilot remains a 10–15 asset proof of concept.",
    ]
    for i, text in enumerate(notes):
        r = note_r + i
        c = ws.cell(row=r, column=1, value="• " + text)
        c.font = Font(name=FONT, size=9, color=MUTED)
        c.alignment = Alignment(wrap_text=True, vertical="top")
        ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=12)
        ws.row_dimensions[r].height = 24
    ws.freeze_panes = f"B{start}"

    # ======================= 5. Sensitivity ================================
    ws = wb.create_sheet("Sensitivity")
    ws.sheet_view.showGridLines = False
    for col, w in {"A": 26, "B": 14, "C": 14, "D": 14, "E": 14, "F": 14, "G": 14, "H": 3, "I": 40}.items():
        ws.column_dimensions[col].width = w
    title(ws, "A1", "Sensitivity — defaults and cost of money", 18)
    subtitle(ws, "A2", "How the contribution per asset and the 12-month plan move with net credit loss and cost of funds.")

    section(ws, 4, 1, 7, "Contribution per asset (RWF) by net credit loss and cost of funds")
    cof_values = [0.0, 0.08, 0.12, 0.16, 0.20, 0.24]
    hdr = 5
    ws.cell(row=hdr, column=1, value="Net credit loss ↓ / Cost of funds →").fill = PatternFill("solid", fgColor=GREEN_MID)
    ws.cell(row=hdr, column=1).font = Font(name=FONT, size=9, bold=True, color=WHITE)
    ws.cell(row=hdr, column=1).alignment = Alignment(wrap_text=True, vertical="center")
    ws.cell(row=hdr, column=1).border = BORDER
    for j, cof in enumerate(cof_values):
        c = ws.cell(row=hdr, column=2 + j, value=cof)
        c.number_format = PCT
        c.fill = PatternFill("solid", fgColor=GREEN_MID)
        c.font = Font(name=FONT, size=9, bold=True, color=WHITE)
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = BORDER
    ws.row_dimensions[hdr].height = 30
    ecl_values = [0.01, 0.015, 0.02, 0.025, 0.03, 0.035, 0.04, 0.045, 0.05, 0.06]
    for i, ecl in enumerate(ecl_values):
        r = hdr + 1 + i
        ac = ws.cell(row=r, column=1, value=ecl)
        ac.number_format = PCT
        ac.font = Font(name=FONT, size=10, bold=True, color=INK)
        ac.fill = PatternFill("solid", fgColor=GOLD_LIGHT)
        ac.border = BORDER
        ac.alignment = Alignment(horizontal="center")
        for j in range(len(cof_values)):
            col_letter = get_column_letter(2 + j)
            f = (
                f"={A}B11-{A}B13*({A}B33+{A}B36)-$A{r}*{A}B36-{A}B15-{A}B33/2*{col_letter}${hdr}*{A}B8/12"
            )
            c = ws.cell(row=r, column=2 + j, value=f)
            c.number_format = RWF
            c.font = Font(name=FONT, size=10, bold=(abs(ecl - 0.025) < 1e-9 and abs(cof_values[j] - 0.16) < 1e-9), color=INK)
            c.border = BORDER
            if abs(ecl - 0.025) < 1e-9 and abs(cof_values[j] - 0.16) < 1e-9:
                c.fill = PatternFill("solid", fgColor=GOLD_LIGHT)
    ws.cell(row=hdr + len(ecl_values) + 1, column=1, value="Highlighted cell = base case (2.5% ECL, 16% cost of funds). Negative contribution means the asset loses money after direct costs.").font = Font(name=FONT, size=9, italic=True, color=MUTED)

    # Break-even ECL table
    be_r = hdr + len(ecl_values) + 3
    section(ws, be_r, 1, 7, "Break-even net credit loss at each cost of funds")
    ws.cell(row=be_r + 1, column=1, value="Cost of funds").font = Font(name=FONT, size=9, bold=True, color=MUTED)
    for j, cof in enumerate(cof_values):
        c = ws.cell(row=be_r + 1, column=2 + j, value=cof)
        c.number_format = PCT
        c.font = Font(name=FONT, size=9, bold=True, color=MUTED)
        c.alignment = Alignment(horizontal="center")
    ws.cell(row=be_r + 2, column=1, value="Break-even ECL (% of instalments)").font = Font(name=FONT, size=10, bold=True, color=INK)
    ws.cell(row=be_r + 2, column=1).alignment = Alignment(wrap_text=True, vertical="center")
    ws.row_dimensions[be_r + 2].height = 26
    for j in range(len(cof_values)):
        col_letter = get_column_letter(2 + j)
        f = f"=({A}B11-{A}B13*({A}B33+{A}B36)-{A}B15-{A}B33/2*{col_letter}{be_r+1}*{A}B8/12)/{A}B36"
        c = ws.cell(row=be_r + 2, column=2 + j, value=f)
        c.number_format = PCT_2
        c.font = Font(name=FONT, size=10, bold=True, color=GREEN)
        c.border = BORDER
        c.alignment = Alignment(horizontal="center")

    # Scenario table (engine outputs)
    sc_r = be_r + 5
    section(ws, sc_r, 1, 7, "12-month scenarios (cohort engine)")
    table_header(ws, sc_r + 1, 1, ["Scenario", "Net credit loss", "Assets financed", "Capital in", "Cash collected", "Operating result", "Closing cash"])
    scenarios = [
        ("Base case", simulate(label="Base")),
        ("Defaults double (5.0%)", simulate(ecl_pct=0.05, label="ECL 5%")),
        ("Defaults at 8.0%", simulate(ecl_pct=0.08, label="ECL 8%")),
        ("Raise delayed (no month-6 capital)", simulate(capital_scale=0.0, label="No raise")),
        ("Opex +25%", simulate(opex_scale=1.25, label="Opex +25%")),
        ("Downside: 5% ECL, opex +25%, no raise", simulate(ecl_pct=0.05, opex_scale=1.25, capital_scale=0.0, label="Downside")),
    ]
    for i, (label, (_, summ)) in enumerate(scenarios):
        r = sc_r + 2 + i
        vals = [label, summ["ecl_pct"], summ["assets"], summ["capital"], summ["collections"], summ["op_result"], summ["closing_cash"]]
        fmts = [None, PCT, NUM, RWF, RWF, RWF, RWF]
        for j, v in enumerate(vals):
            c = ws.cell(row=r, column=1 + j, value=v)
            if fmts[j]:
                c.number_format = fmts[j]
            c.font = Font(name=FONT, size=10, bold=(j == 0), color=INK)
            c.border = BORDER
            if i == 0:
                c.fill = PatternFill("solid", fgColor=GOLD_LIGHT)
    ws.cell(row=sc_r + 2 + len(scenarios) + 1, column=1, value="Scenario values come from the cohort engine in scripts/build_finance_model.py. 'Raise delayed' sets the month-6 capital to zero; 'Downside' also adds 5% ECL and 25% higher opex. Negative closing cash means the plan needs more capital or lower fixed costs.").font = Font(name=FONT, size=9, italic=True, color=MUTED)
    ws.merge_cells(start_row=sc_r + 2 + len(scenarios) + 1, start_column=1, end_row=sc_r + 2 + len(scenarios) + 1, end_column=7)
    ws.row_dimensions[sc_r + 2 + len(scenarios) + 1].height = 26
    ws.cell(row=sc_r + 2 + len(scenarios) + 1, column=1).alignment = Alignment(wrap_text=True, vertical="top")

    # ======================= 6. Pilot KPIs =================================
    ws = wb.create_sheet("Pilot KPIs")
    ws.sheet_view.showGridLines = False
    for col, w in {"A": 4, "B": 34, "C": 24, "D": 46, "E": 24}.items():
        ws.column_dimensions[col].width = w
    title(ws, "A1", "Pilot KPIs — what must be true after the first 30–90 days", 18)
    subtitle(ws, "A2", "Targets from the Hanga Pitchfest plan; all are measurable from the Kora admin console or a short customer survey.")
    table_header(ws, 4, 1, ["#", "Metric", "Target", "How it is measured", "Data source"])
    kpis = [
        ("Assets financed in the pilot", "5–10 assets", "Count of contracts created from the RWF 3.0M pilot pool", "Admin · Overview / Repayments"),
        ("Pilot pool deployed", "RWF 1.5M–3.0M", "Wholesale paid + fees from the pilot pool", "Admin · Overview KPI"),
        ("On-time repayment rate", "> 90%", "Instalments paid on or before due date ÷ instalments due to date", "Admin · Overview (target marker at 90%)"),
        ("Net credit loss", "≤ 2.5% of instalments", "Written-off balance net of recoveries ÷ instalments due", "Repayments + finance sheet"),
        ("Average ticket", "RWF 300k–1.45M", "Cash price of financed assets (avg RWF 620k in the model)", "Contracts"),
        ("Down payment", "10–20%", "Down payment ÷ cash price per contract", "Contracts / quote"),
        ("Decision time", "≤ 1 business day", "Submitted → approved/declined timestamp", "Admin · Applications"),
        ("Release time", "≤ 1 working day", "Approval → handover note timestamp", "Distributor handover notes"),
        ("Reminder delivery", "≥ 95% sent", "Message log rows sent ÷ reminders attempted", "message_logs"),
        ("MoMo unlock time", "≤ 15 minutes", "Payment confirmed → device unlocked timestamp", "Lockout events (source: payment)"),
        ("Manual lock audit", "100% of manual actions have a reason", "Lockout events with source = manual and reason recorded", "Admin · Lockouts audit trail"),
        ("Customer income lift", "≥ 30% by month 3", "Self-reported monthly income before vs after (short survey)", "Pilot customer survey (12–20 customers)"),
        ("RDB registration", "Complete before launch", "RDB certificate and TIN on file", "Corporate records"),
        ("Distributor pipeline", "3+ LOIs / MoUs in Kigali", "Signed LOIs or MoUs; 1 distributor live in month 1", "Partnership folder"),
        ("Customer acquisition cost", "≤ RWF 20,000 / asset", "Field and marketing spend ÷ assets financed", "Finance sheet"),
        ("Pilot customer NPS / satisfaction", "≥ 4.0 / 5", "Post-release and month-2 satisfaction check", "Survey / WhatsApp follow-up"),
        ("Data protection compliance", "Consent recorded for 100%", "Guarantor consent + MoMo data consent on file; NCSA registration done", "Applications + legal checklist"),
    ]
    for i, (metric, target, measure, source) in enumerate(kpis):
        r = 5 + i
        vals = [i + 1, metric, target, measure, source]
        for j, v in enumerate(vals):
            c = ws.cell(row=r, column=1 + j, value=v)
            c.font = Font(name=FONT, size=10, bold=(j == 1), color=INK)
            c.border = BORDER
            c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center" if j == 0 else "left")
            if i % 2 == 1:
                c.fill = PatternFill("solid", fgColor=CREAM)
        ws.row_dimensions[r].height = 28
    r_after = 5 + len(kpis) + 1
    c = ws.cell(row=r_after, column=1, value="Targets for the 30-day launch. Green across the first six rows is the evidence needed to open the seed conversation; income lift and NPS come from the first 12–20 customers at month 3.")
    c.font = Font(name=FONT, size=9, italic=True, color=MUTED)
    ws.merge_cells(start_row=r_after, start_column=1, end_row=r_after, end_column=5)
    ws.cell(row=r_after, column=1).alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[r_after].height = 26

    OUT.parent.mkdir(parents=True, exist_ok=True)
    wb.save(OUT)
    print(f"Wrote {OUT.relative_to(ROOT)}")
    print(f"  Base: {s['assets']} assets, capital in {s['capital']:,.0f}, closing cash {s['closing_cash']:,.0f}, operating result {s['op_result']:,.0f}, portfolio outstanding {s['outstanding']:,.0f}")
    for label, (_, summ) in scenarios:
        print(f"  {label}: assets {summ['assets']}, closing cash {summ['closing_cash']:,.0f}, operating result {summ['op_result']:,.0f}")


if __name__ == "__main__":
    build()
