# Finance model — summary

The workbook [`unit-economics.xlsx`](unit-economics.xlsx) holds the Kora unit economics and 12-month RWF plan.
It is rebuilt by [`scripts/build_finance_model.py`](../../scripts/build_finance_model.py) (`backend/.venv/bin/python scripts/build_finance_model.py`).

> Planning estimates for the Kigali pilot, not an audited forecast. Validate prices, demand, default experience and the legal structure before committing capital.

## Sheets

| Sheet | What it shows |
|---|---|
| Read me | Purpose, how to read the model, key outputs, colour key |
| Assumptions | Every input (gold cells): pricing, risk, pilot capital, opex, demand caps, computed per-asset values |
| Unit economics | Per-asset P&L with live formulas: pilot-funded (0% cost of funds) vs scale-funded (16% p.a.) |
| 12-Month cashflow | Month-by-month cohort engine: new assets, collections, fees, wholesale, opex, capital, closing cash, accrual P&L |
| Sensitivity | Contribution grid (net credit loss 1–6% × cost of funds 0–24%), break-even loss table, 12-month scenarios |
| Pilot KPIs | Targets and measurement source for the 30–90 day pilot |

**Live formulas:** Assumptions → Unit economics and the Sensitivity grid and break-even table.
**Engine outputs:** the 12-Month cashflow values, the scenario table and the Read me outputs come from the cohort engine in the script. Re-run the script after changing engine inputs (capital, opex, demand caps, ECL).

## Base case (per asset)

Average asset RWF 620,000 · 15% down · 9 months · 16% flat service charge · 7.5% distributor commission · 1.5% collection fee · 2.5% net credit loss · RWF 20,000 field cost.

| Line | Pilot-funded | Scale-funded |
|---|---:|---:|
| Service charge income | 84,320 | 84,320 |
| Distributor commission income | 46,500 | 46,500 |
| **Gross revenue** | **130,820** | **130,820** |
| Payment collection fees | (10,565) | (10,565) |
| Expected net credit loss | (15,283) | (15,283) |
| Cost of funds | 0 | (31,620) |
| Field onboarding (CAC) | (20,000) | (20,000) |
| **Contribution per asset** | **84,972** | **53,352** |
| Contribution margin | 65% | 41% |

Cash needed per asset at onboarding: **RWF 501,895** (wholesale 573,500 − down 93,000 + fee on down + 20,000 field cost).

## 12-month plan (base case)

Capital in: RWF 3,000,000 pilot pool + RWF 4,500,000 operating grant in month 1; RWF 20,000,000 seed/SAFI raise in month 6 → **RWF 27,500,000**.
Opex: RWF 750,000/month in months 1–6, RWF 1,550,000/month in months 7–12. Minimum cash buffer RWF 300,000.

| Month | New assets | Cash collected | Capital in | Closing cash |
|---:|---:|---:|---:|---:|
| 1 | 4 | 372,000 | 7,500,000 | 4,742,420 |
| 2 | 4 | 636,905 | – | 2,245,772 |
| 3 | 3 | 808,811 | – | 511,950 |
| 4 | 0 | 728,490 | – | 479,513 |
| 5 | 0 | 728,490 | – | 447,075 |
| 6 | 6 | 1,286,490 | 20,000,000 | 17,403,267 |
| 7 | 10 | 2,055,848 | – | 11,943,277 |
| 8 | 12 | 2,904,111 | – | 6,131,827 |
| 9 | 12 | 3,698,827 | – | 1,103,171 |
| 10 | 4 | 3,484,638 | – | 611,539 |
| 11 | 3 | 3,391,638 | – | 621,802 |
| 12 | 3 | 3,391,638 | – | 632,065 |
| **Total** | **61** | **23,487,884** | **27,500,000** | **632,065** |

Cash collected excludes capital in. Service charge revenue is earned over the term, so the accrual result for the 12 months is **−RWF 10,844,792**: revenue of RWF 5,459,789 (service charge earned pro-rata + distributor commission on new assets) less payment fees, expected loss provision, field cost and RWF 13,800,000 of opex (revenue is still growing as the portfolio seasons). The portfolio outstanding at month 12 is **RWF 18,271,676**. Working capital, not unit profitability, is the binding constraint in year one.

## Scenarios

| Scenario | Assets | Closing cash | Operating result |
|---|---:|---:|---:|
| Base case (2.5% ECL) | 61 | 632,065 | (10,844,792) |
| Defaults double (5.0%) | 60 | 620,460 | (11,773,143) |
| Defaults at 8.0% | 59 | 461,328 | (12,858,390) |
| Seed raise missed (no month-6 capital) | 11 | (6,080,346) | (12,851,857) |
| Opex +25% | 51 | 635,425 | (14,603,393) |
| Downside: 5% ECL, opex +25%, no raise | 10 | (9,684,126) | (16,538,844) |

The "seed raise missed" case keeps months 7–12 opex at RWF 1.55M, so cash goes negative: the scale-phase cost base only makes sense with the raise.

## Reading the model

- **Every 1 percentage point of net credit loss costs about RWF 6,113 per asset** (1% of RWF 611,320 total instalments). At a 16% cost of funds the break-even loss rate is about 11.2% of instalments; at 0% cost of funds it is about 16.4%.
- **Contribution covers fixed costs at 29 assets per month** (RWF 1.55M ÷ RWF 53,352 scale-funded contribution).
- **The pilot pool supports about 6 assets** before early collections recycle (RWF 3.0M ÷ RWF 501,895); the plan spreads 11 assets over months 1–3 using the first down payments and collections.
- Distributor commission is set off against the wholesale price, so it is collected at source rather than invoiced later.
- The model assumes instalment collections and service-charge earning start the month after financing (conservative timing).
