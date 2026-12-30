import Link from "next/link";
import {
  ArrowRight,
  ArrowUpRight,
  BadgeCheck,
  Banknote,
  CalendarClock,
  Check,
  ChevronRight,
  FileCheck2,
  HandCoins,
  LockKeyhole,
  MapPin,
  PackageCheck,
  ShieldCheck,
  Smartphone,
  Store,
  Users,
} from "lucide-react";
import { FeaturedTools } from "@/components/FeaturedTools";

const STEPS = [
  {
    number: "01",
    title: "Pick a tool",
    body: "Choose a phone, blender, freezer, sewing machine, solar kit or e-moto from a vetted Kigali distributor.",
    icon: Store,
  },
  {
    number: "02",
    title: "Get checked in 3 steps",
    body: "Share your National ID, six months of MoMo history and one guarantor. No land title. No payslip.",
    icon: FileCheck2,
  },
  {
    number: "03",
    title: "Get it from the distributor",
    body: "Pay your 10–20% down payment, sign your hire-purchase agreement and collect your tool.",
    icon: PackageCheck,
  },
  {
    number: "04",
    title: "Pay as you earn. Own it at the end.",
    body: "Daily or weekly MoMo installments come out of what the tool earns. The final payment transfers ownership to you.",
    icon: HandCoins,
  },
];

const FAQS = [
  {
    q: "Who can apply for Kora financing?",
    a: "Small business owners, informal traders and gig workers in Rwanda with a registered mobile money line and a guarantor. The pilot focuses on Kigali, starting with tailors, juice bars, shops, salons and moto-taxi riders.",
  },
  {
    q: "Do I need land or a title deed?",
    a: "No. Kora is a hire-purchase product, not a secured bank loan. We look at your six-month MoMo cashflow, your guarantor and the income the tool can generate.",
  },
  {
    q: "How is the price calculated?",
    a: "Pick a down payment of 10–20% and a term of 6, 9 or 12 months. The service charge is a flat 12%, 16% or 20% on the financed amount. Every number is shown in RWF before you apply. There are no hidden fees.",
  },
  {
    q: "How does remote device lock work?",
    a: "Smartphones, tablets and e-motos have remote device management. If an installment is still unpaid after a 2-day grace period, the device pauses. It unlocks as soon as the overdue amount is cleared through MoMo. Physical tools do not have remote lock; they rely on your cashflow score, guarantor and community follow-up.",
  },
  {
    q: "Who owns the tool while I am paying?",
    a: "Kora keeps legal ownership under the hire-purchase agreement until the final installment is paid. You have full use of the tool from day one. When the last payment clears, ownership passes to you.",
  },
  {
    q: "Is Kora a bank?",
    a: "No. Kora is a hire-purchase platform. Our structure keeps title to the asset until the final installment. As we grow, we plan to partner with a licensed SACCO or microfinance institution for regulated balance-sheet lending.",
  },
];

const REGIONS = [
  { country: "Rwanda", city: "Kigali", rail: "MTN MoMo · Airtel Money", phase: "Pilot live", tone: "live" },
  { country: "Uganda", city: "Kampala", rail: "MTN MoMo · Airtel Money", phase: "Phase 2", tone: "next" },
  { country: "Kenya", city: "Nairobi", rail: "M-Pesa", phase: "Phase 2", tone: "next" },
  { country: "Tanzania · DRC", city: "Dar es Salaam · Kinshasa", rail: "Local mobile money rails", phase: "Phase 3", tone: "later" },
];

export default function HomePage() {
  return (
    <>
      <section className="hero">
        <div className="container hero-grid">
          <div className="hero-copy">
            <p className="eyebrow">
              <span className="pulse-dot" /> Pilot live in Kigali · 30-day launch
            </p>
            <h1>
              Own the tool.
              <br />
              <em>Grow the work.</em>
            </h1>
            <p className="hero-lead">
              Kora finances smartphones, sewing machines, fridges, e-motos and more for Rwandan hustlers. Pay 10–20%
              today. Pay the rest daily or weekly from what the tool earns.
            </p>
            <div className="hero-ctas">
              <Link href="/catalog" className="btn btn-primary btn-lg">
                Browse tools <ArrowRight size={18} />
              </Link>
              <Link href="#how-it-works" className="btn btn-ghost btn-lg">
                See how it works
              </Link>
            </div>
            <div className="hero-trust">
              <span>
                <Check size={15} /> No land title
              </span>
              <span>
                <Check size={15} /> 10–20% down
              </span>
              <span>
                <Check size={15} /> MoMo & Airtel Money
              </span>
            </div>
          </div>

          <div className="hero-visual">
            <div className="hero-frame">
              <img src="/assets/hero-scene.svg" alt="A Kigali juice bar owner at her counter with a commercial blender" />
            </div>
            <div className="float-card float-card-top">
              <div className="float-card-head">
                <span className="avatar-dot">A</span>
                <div>
                  <strong>Amina&apos;s juice bar</strong>
                  <span>Kimironko Market</span>
                </div>
              </div>
              <p className="float-tool">Commercial blender</p>
              <div className="float-pay-row">
                <strong>RWF 8,764</strong>
                <span>/ week</span>
              </div>
              <div className="mini-progress">
                <span style={{ width: "22%" }} />
              </div>
              <p className="float-note">8 of 36 payments cleared · paid from the morning rush</p>
            </div>
            <div className="float-card float-card-bottom">
              <span className="float-icon">
                <LockKeyhole size={18} />
              </span>
              <div>
                <strong>Paused? Pay and it unlocks.</strong>
                <span>Clear the overdue amount on MoMo and get back to work.</span>
              </div>
            </div>
            <div className="hero-stamp" aria-hidden="true">
              <span>10–20%</span>
              <small>down today</small>
            </div>
          </div>
        </div>

        <div className="container">
          <div className="hero-stats">
            <div>
              <strong>10–20%</strong>
              <span>Down payment</span>
            </div>
            <div>
              <strong>6–12 months</strong>
              <span>Flexible term</span>
            </div>
            <div>
              <strong>Daily or weekly</strong>
              <span>Small MoMo installments</span>
            </div>
            <div>
              <strong>0</strong>
              <span>Land titles required</span>
            </div>
          </div>
        </div>
      </section>

      <div className="people-strip" aria-label="Who Kora is built for">
        <div className="people-strip-inner">
          <span>Tailors</span>
          <i />
          <span>Juice bars</span>
          <i />
          <span>Moto-taxi riders</span>
          <i />
          <span>Market vendors</span>
          <i />
          <span>Delivery couriers</span>
          <i />
          <span>Salons & kiosks</span>
          <i />
          <span>Tailors</span>
          <i />
          <span>Juice bars</span>
          <i />
          <span>Moto-taxi riders</span>
          <i />
          <span>Market vendors</span>
        </div>
      </div>

      <section className="section problem-section" id="why">
        <div className="container">
          <div className="section-head split">
            <div>
              <p className="eyebrow">The gap</p>
              <h2>
                The tool is not the problem.
                <br />
                <em>The deposit is.</em>
              </h2>
            </div>
            <p className="section-lead">
              A blender, freezer or smartphone can pay for itself. But banks ask for land-title collateral and charge
              15–20%+ interest. Daily earners without payslips get left at the door.
            </p>
          </div>

          <div className="problem-grid">
            <article className="problem-card problem-card-main">
              <span className="problem-big">RWF 300k–2M</span>
              <h3>The price of a livelihood</h3>
              <p>
                One productive asset sits just out of reach for a tailor, juice seller or courier who already has the
                customers.
              </p>
            </article>
            <article className="problem-card">
              <span className="problem-icon">
                <Banknote size={20} />
              </span>
              <h3>Collateral they do not have</h3>
              <p>A land title, a payslip and a formal credit file lock out most informal traders.</p>
            </article>
            <article className="problem-card">
              <span className="problem-icon">
                <CalendarClock size={20} />
              </span>
              <h3>Income arrives by the day</h3>
              <p>Rent, stock and school fees are weekly. A monthly loan payment does not fit how the money comes in.</p>
            </article>
            <article className="problem-quote">
              <p>
                &ldquo;I could finish the order in one week. I just needed the machine.&rdquo;
              </p>
              <span>The customer we are building for</span>
            </article>
          </div>
        </div>
      </section>

      <section className="section steps-section" id="how-it-works">
        <div className="container">
          <div className="section-head center">
            <p className="eyebrow">How Kora works</p>
            <h2>
              From &ldquo;I need it&rdquo; to <em>&ldquo;I own it.&rdquo;</em>
            </h2>
            <p className="section-lead">
              Four clear steps. One hire-purchase agreement. No surprises in the fine print.
            </p>
          </div>
          <div className="steps-grid">
            {STEPS.map((step) => {
              const Icon = step.icon;
              return (
                <article className="step-card" key={step.number}>
                  <div className="step-top">
                    <span className="step-number">{step.number}</span>
                    <span className="step-icon">
                      <Icon size={22} />
                    </span>
                  </div>
                  <h3>{step.title}</h3>
                  <p>{step.body}</p>
                </article>
              );
            })}
          </div>
          <div className="steps-cta">
            <Link href="/apply" className="btn btn-primary">
              Start your application <ArrowRight size={16} />
            </Link>
            <span>About 5 minutes. Have your National ID and MoMo statement ready.</span>
          </div>
        </div>
      </section>

      <section className="section featured-section" id="tools">
        <div className="container">
          <div className="section-head split">
            <div>
              <p className="eyebrow">Pilot catalogue</p>
              <h2>
                Tools that <em>pay for themselves.</em>
              </h2>
            </div>
            <p className="section-lead">
              Stocked by Kigali distributors. Prices are real RWF cash prices; your installment is fixed from day one.
            </p>
          </div>
          <FeaturedTools />
        </div>
      </section>

      <section className="section moat-section">
        <div className="container">
          <div className="section-head split light">
            <div>
              <p className="eyebrow eyebrow-light">Built for trust</p>
              <h2>
                De-risked by design.
                <br />
                <em>Not by collateral.</em>
              </h2>
            </div>
            <p className="section-lead">
              Two asset types, two protection layers, one legal structure. Kora stays protected while the customer
              keeps working.
            </p>
          </div>

          <div className="moat-grid">
            <article className="moat-card moat-digital">
              <span className="moat-chip">
                <LockKeyhole size={14} /> Digital tools
              </span>
              <h3>Paused when late. Unlocked when paid.</h3>
              <p>
                Smartphones, tablets and e-motos have remote device management. After a 2-day grace period, a late
                account pauses the device. A MoMo payment clears the overdue amount and unlocks it instantly.
              </p>
              <div className="lock-flow">
                <span>Installment late</span>
                <ChevronRight size={14} />
                <span>Grace period</span>
                <ChevronRight size={14} />
                <span>Device pauses</span>
                <ChevronRight size={14} />
                <span>MoMo payment</span>
                <ChevronRight size={14} />
                <span className="is-good">Back to work</span>
              </div>
              <div className="moat-visual">
                <img src="/assets/smartphone.svg" alt="" />
              </div>
            </article>

            <article className="moat-card moat-physical">
              <span className="moat-chip moat-chip-gold">
                <ShieldCheck size={14} /> Physical tools
              </span>
              <h3>No black box? No problem.</h3>
              <p>
                Blenders, freezers, sewing machines and solar kits are protected by three layers that already exist in
                the community.
              </p>
              <ul className="check-list">
                <li>
                  <span className="check-icon">
                    <Check size={14} />
                  </span>
                  <div>
                    <strong>6-month MoMo cashflow score</strong>
                    <span>We read real money in and out, not a payslip.</span>
                  </div>
                </li>
                <li>
                  <span className="check-icon">
                    <Check size={14} />
                  </span>
                  <div>
                    <strong>One guarantor on record</strong>
                    <span>A person who knows the customer and signs up before approval.</span>
                  </div>
                </li>
                <li>
                  <span className="check-icon">
                    <Check size={14} />
                  </span>
                  <div>
                    <strong>Cooperative and community backing</strong>
                    <span>Tailoring groups, market associations and savings groups stand behind the customer.</span>
                  </div>
                </li>
                <li>
                  <span className="check-icon">
                    <Check size={14} />
                  </span>
                  <div>
                    <strong>Title stays with Kora</strong>
                    <span>Ownership passes only after the final installment clears.</span>
                  </div>
                </li>
              </ul>
            </article>
          </div>
        </div>
      </section>

      <section className="section region-section">
        <div className="container">
          <div className="section-head split">
            <div>
              <p className="eyebrow">Regional scalability</p>
              <h2>
                Built in Kigali.
                <br />
                <em>Ready for the region.</em>
              </h2>
            </div>
            <p className="section-lead">
              The same playbook travels: local distributors, local mobile money rails and a device-lock gateway. Only
              the integrations change from market to market.
            </p>
          </div>
          <div className="region-grid">
            {REGIONS.map((region) => (
              <article className={`region-card region-${region.tone}`} key={region.country}>
                <div className="region-top">
                  <span className="region-pin">
                    <MapPin size={15} />
                  </span>
                  <span className="region-phase">{region.phase}</span>
                </div>
                <h3>{region.country}</h3>
                <p className="region-city">{region.city}</p>
                <p className="region-rail">
                  <Smartphone size={14} /> {region.rail}
                </p>
              </article>
            ))}
          </div>
          <div className="region-note">
            <BadgeCheck size={18} />
            <p>
              <strong>One platform, local rails.</strong> Payments, reminders and lockout are adapters, not rewrites.
              The scoring rule and hire-purchase agreement stay consistent across markets.
            </p>
          </div>
        </div>
      </section>

      <section className="section distributor-section" id="distributors">
        <div className="container">
          <div className="distributor-panel">
            <div className="distributor-copy">
              <p className="eyebrow">For distributors</p>
              <h2>
                You hold the inventory.
                <br />
                <em>We unlock the buyers.</em>
              </h2>
              <p>
                Partner with Kora to sell more equipment without carrying the collection risk. We vet the customer,
                collect the installments and handle the follow-up. You get paid your wholesale price when the sale is
                approved.
              </p>
              <ul className="distributor-list">
                <li>
                  <Check size={16} /> 5–10% commission on every asset sold through Kora
                </li>
                <li>
                  <Check size={16} /> New buyers who cannot pay the full cash price today
                </li>
                <li>
                  <Check size={16} /> Simple MoU, clear stock and warranty terms
                </li>
              </ul>
              <a
                href="mailto:partners@kora.rw?subject=Kora%20distributor%20partnership"
                className="btn btn-dark btn-lg"
              >
                Talk to our partnerships team <ArrowUpRight size={17} />
              </a>
            </div>
            <div className="distributor-stats">
              <div className="dist-stat">
                <span>Commission</span>
                <strong>5–10%</strong>
                <small>on every asset sold</small>
              </div>
              <div className="dist-stat">
                <span>Pilot goal</span>
                <strong>3+</strong>
                <small>Kigali distributor LOIs</small>
              </div>
              <div className="dist-stat">
                <span>Pilot pool</span>
                <strong>RWF 3M</strong>
                <small>first 5–10 assets</small>
              </div>
              <div className="dist-quote">
                <Users size={20} />
                <p>Your stock. Our underwriting. Their tool.</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="section faq-section">
        <div className="container faq-grid">
          <div>
            <p className="eyebrow">Questions, answered</p>
            <h2>
              Before you <em>apply.</em>
            </h2>
            <p className="section-lead">
              Still unsure? Write to <a href="mailto:hello@kora.rw">hello@kora.rw</a> and a real person will reply.
            </p>
          </div>
          <div className="faq-list">
            {FAQS.map((item) => (
              <details key={item.q} className="faq-item">
                <summary>
                  {item.q}
                  <span className="faq-plus" aria-hidden="true" />
                </summary>
                <p>{item.a}</p>
              </details>
            ))}
          </div>
        </div>
      </section>

      <section className="final-cta">
        <div className="container final-cta-inner">
          <div>
            <p className="eyebrow eyebrow-light">Your next customer is waiting</p>
            <h2>
              Put a tool to work.
              <br />
              <em>Start paying from what it earns.</em>
            </h2>
          </div>
          <div className="final-cta-actions">
            <Link href="/catalog" className="btn btn-primary btn-lg">
              Browse tools <ArrowRight size={18} />
            </Link>
            <Link href="/login" className="btn btn-light-outline btn-lg">
              Check my payments
            </Link>
          </div>
        </div>
      </section>
    </>
  );
}
