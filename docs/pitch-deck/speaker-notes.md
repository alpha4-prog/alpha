# Kora — Hanga Pitchfest 2026 · Speaker notes

**Total time:** about 6 minutes 30 seconds for a 7-minute slot. If you have 5 minutes, cut slides 6 and 8 to 20 seconds each and skip the roadmap detail on slide 10.
**Before you pitch:** replace `[Founder name]`, team details and contact numbers; open the live demo login and `docs/finance/unit-economics.xlsx` in browser tabs for Q&A; rights are in `docs/legal/`.

| Slide | Time | Say this in one line |
|---|---|---|
| 1 | 0:00–0:25 | Own the tool. Grow the work. |
| 2 | 0:25–1:05 | Banks want land title; Kora wants cashflow. |
| 3 | 1:05–1:55 | RWF 48,000 today, RWF 8,764 a week, own it in 9 months. |
| 4 | 1:55–2:35 | It is already built and runs end to end. |
| 5 | 2:35–3:25 | Pause late digital tools; score and guarantee physical ones; keep title. |
| 6 | 3:25–4:10 | 30 days, one distributor, 5–10 assets, 90% on time. |
| 7 | 4:10–5:00 | RWF 130k revenue and an RWF 85k pilot contribution per asset. |
| 8 | 5:00–5:35 | One Kigali city, RWF 327M revenue pool at 1% penetration. |
| 9 | 5:35–6:10 | RWF 20M buys 61 assets and the SACCO term sheet. |
| 10 | 6:10–6:30 | 30 days, 12 months, the region. |

---

## Slide 1 — Title: Own the tool. Grow the work.

**TIMING** 0:00–0:25 (25s)  
Open: 'In Rwanda, the tool is not the problem — the deposit is. Kora lets a tailor, a juice-bar owner or a moto rider own that tool by paying 10 to 20 percent today, then daily or weekly mobile-money instalments from what it earns. Own the tool. Grow the work.'  
Keep this short; the next slide names the customer's pain.

## Slide 2 — The problem: the tool is not the problem, the deposit is

**TIMING** 0:25–1:05 (40s)  
The customer is not short of work — she is short of the tool. Assets cost RWF 300,000 to 2,000,000. Banks want land title and charge 15 to 20 percent plus. And even if she qualified, a monthly loan does not match daily or weekly income. That mismatch is the opening for Kora.  
Use the quote as a story: one week of orders would pay for the machine if she could buy it today.

## Slide 3 — The solution: pay as you earn, own it at the end

**TIMING** 1:05–1:55 (50s)  
Four steps. Pick a tool, apply in three steps with the National ID, six months of MoMo history and one guarantor. Pay 10 to 20 percent down and collect from the distributor. Then pay daily or weekly through MoMo and own it on the last payment.  
Walk through the blender example: RWF 48,000 today, RWF 8,764 a week for 36 weeks, flat 16 percent service charge, total RWF 363,520. Every number is fixed in RWF before she applies — no hidden fees.

## Slide 4 — The product: a working MVP, not a mock-up

**TIMING** 1:55–2:35 (40s)  
This is not a slideware idea. The MVP is built and runs end to end: the customer app on the left shows a real locked-device state with a one-tap MoMo payment that unlocks it instantly; the ops console on the right controls the lockout engine with a two-day grace period and an audit trail.  
Behind it: Next.js front end, FastAPI and PostgreSQL, a scoring engine, a hire-purchase schedule generator, Paypack and MDM adapter layers with mock modes for the demo. If there is Wi-Fi in the room, offer a 30-second live look at the login screen.

## Slide 5 — De-risking & moat: designed for trust, not collateral

**TIMING** 2:35–3:25 (50s)  
This is the moat. For digital assets — phones, tablets, e-motos — we can pause the device after a two-day grace period and unlock it the moment the overdue amount is paid by MoMo. We do not touch the customer's personal data.  
Physical tools have no black box, so we use three layers that already exist in the community: a six-month MoMo cashflow score, one guarantor, and cooperative follow-up. And legally this is hire-purchase: Kora keeps title until the last instalment, with a licensed SACCO or MFI partner as we scale into regulated balance-sheet lending.

## Slide 6 — 30-day Kigali launch: pilot first, then proof

**TIMING** 3:25–4:10 (45s)  
We are honest about where we are: the product is built and tested end to end in demo mode. In the next 30 days we sign one Kigali distributor, finance the first five to ten assets from a RWF 1.5 to 3 million pool, switch on live Paypack collections and WhatsApp reminders, register with RDB and collect three or more distributor letters of intent.  
The scorecard on the right is what we hold ourselves to: above 90 percent on-time repayment, net credit loss at or below 2.5 percent, and a measured income lift for customers by month three.

## Slide 7 — Business model & unit economics

**TIMING** 4:10–5:00 (50s)  
We earn two ways on every asset: a flat service charge of 12 to 20 percent on the amount financed, and a five to ten percent distributor commission on the cash price. On the average RWF 620,000 asset that is RWF 130,820 of revenue.  
After mobile-money fees, expected credit loss and field cost, the pilot pool keeps about RWF 85,000 per asset — a 65 percent contribution margin. Once we borrow working capital at 16 percent, the contribution is still RWF 53,000, or 41 percent. That covers RWF 1.55 million monthly operating cost at about 29 assets a month. In year one the plan finances 61 assets and ends with an RWF 18.3 million portfolio, funded by RWF 27.5 million of pool, grant and seed capital.

## Slide 8 — Market & regional scalability

**TIMING** 5:00–5:35 (35s)  
Start with the number on the left, and label it as a bottom-up estimate: if Kigali has around 250,000 active informal businesses and just one percent finance a RWF 620,000 asset a year, that is 2,500 assets, RWF 1.55 billion of origination and a RWF 327 million revenue pool — in one city. At five percent it is over RWF 1.3 billion of revenue.  
The same playbook then travels to Kampala, Nairobi, Dar es Salaam and Kinshasa. Only the mobile-money rail changes — M-Pesa in Kenya, MTN and Airtel elsewhere. The scoring, the contract and the console stay the same.

## Slide 9 — The ask: RWF 20M for 12 months

**TIMING** 5:35–6:10 (35s)  
We are asking for RWF 20 million after the pilot: 60 percent ring-fenced for the loan book, 25 percent for the collections and support team, 15 percent for live integrations, legal and compliance. In 12 months that buys 61 financed assets, an RWF 18.3 million live portfolio, three distributor partners, above 90 percent on-time repayment and one SACCO or MFI facility term sheet for regulated lending.  
Replace the team block with your real names and experience before pitching. Ask the room for three distributor introductions and mentorship as well as the capital.

## Slide 10 — Close: roadmap and contact

**TIMING** 6:10–6:30 (20s)  
Close with the vision in one breath: in 30 days we prove it with ten assets; in 12 months, sixty-one assets and the data to unlock a SACCO facility; and then the same playbook goes to Kampala, Nairobi, Dar es Salaam and Kinshasa.  
'Own the tool. Grow the work.' Then stop talking and invite questions. Have the live demo and the finance model open in tabs for Q&A.

---

## Likely questions and short answers

**How do you know customers will pay?**  
On-time repayment is the pilot's first KPI (>90%). Digital tools can be paused after a 2-day grace period and unlock when paid; physical tools rely on the six-month MoMo cashflow score, a guarantor and community follow-up. Our model assumes a 2.5% net credit loss and the sensitivity sheet tests up to 8%.

**Is remote device locking legal in Rwanda?**  
The hire-purchase agreement includes a narrow, consented device-management clause limited to pausing non-essential functions after the grace period, with no access to personal content. The draft is in docs/legal/ and must be reviewed by Rwandan counsel before launch; the clause is written to exclude emergency services and data collection.

**Is this a bank or lending?**  
No. Kora is a hire-purchase platform: we buy the tool and keep title until the last instalment. At scale we intend to partner with a licensed SACCO or MFI for regulated balance-sheet lending, which is also the route to a cheaper cost of funds.

**Why 16% flat and not an interest rate?**  
A flat service charge of 12–20% over 6–12 months is fixed in RWF before the customer applies, with no hidden fees, and the total cost is shown in the calculator. The model's annualised revenue yield on the amount financed is about 33%, which covers payment fees, loss and cost of funds.

**How is the RWF 3M pilot pool used?**  
It ring-fences asset stock: with an average RWF 620,000 asset and 15% down, about RWF 500,000 of cash is needed per asset at onboarding, so the RWF 3M pool supports 5–6 assets before early collections recycle. The operating grant is kept separate from the asset pool.

**What does Paypack / the MDM partner need to integrate?**  
Paypack: collections via cash-in and a signed webhook to /api/payments/webhook. MDM: a signed JSON webhook with lock/unlock actions and a device identifier. Both adapters are implemented and switch on by environment variable — details are in docs/api-specs.md.

**What if a distributor does not pay commission?**  
Commission is set off against the wholesale price before Kora pays, so it is collected at source; the MoU template (docs/legal/distributor-mou.md) makes this explicit.
