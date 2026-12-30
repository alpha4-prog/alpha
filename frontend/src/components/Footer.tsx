import Link from "next/link";
import { Logo } from "./Logo";

export function Footer() {
  return (
    <footer className="footer">
      <div className="container footer-grid">
        <div className="footer-brand">
          <Logo light />
          <p>
            Tools today. Paid from the work.
            <br />
            Hire-purchase for productive assets, built in Kigali.
          </p>
          <span className="footer-badge">Pilot market · Rwanda</span>
        </div>
        <div>
          <h4>Explore</h4>
          <Link href="/catalog">Browse tools</Link>
          <Link href="/#how-it-works">How it works</Link>
          <Link href="/#distributors">For distributors</Link>
        </div>
        <div>
          <h4>Your account</h4>
          <Link href="/login">Sign in</Link>
          <Link href="/dashboard">Customer dashboard</Link>
          <Link href="/admin">Operations console</Link>
        </div>
        <div>
          <h4>Talk to us</h4>
          <a href="mailto:hello@kora.rw">hello@kora.rw</a>
          <span>Kigali, Rwanda</span>
          <span>Mon–Sat · 08:00–18:00 CAT</span>
        </div>
      </div>
      <div className="container footer-bottom">
        <span>© 2026 Kora. All rights reserved.</span>
        <span>Kora keeps title to each tool until the final installment is paid.</span>
      </div>
    </footer>
  );
}
