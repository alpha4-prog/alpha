"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { ArrowUpRight, LayoutDashboard, LogOut, Menu, ShieldCheck, X } from "lucide-react";
import { useAuth } from "@/lib/auth";
import { Logo } from "./Logo";

const ADMIN_TABS = [
  { href: "/admin", label: "Overview" },
  { href: "/admin/applications", label: "Applications" },
  { href: "/admin/repayments", label: "Repayments" },
  { href: "/admin/lockouts", label: "Lockouts" },
];

export function Header() {
  const pathname = usePathname();
  const router = useRouter();
  const { user, loading, signOut } = useAuth();
  const [open, setOpen] = useState(false);

  useEffect(() => {
    setOpen(false);
  }, [pathname]);

  const isAdmin = pathname.startsWith("/admin");
  const isAuthPage = pathname.startsWith("/login");

  function handleSignOut() {
    signOut();
    setOpen(false);
    router.push("/");
  }

  if (isAdmin) {
    const activeTab = ADMIN_TABS.slice(1).find((tab) => pathname.startsWith(tab.href)) ?? ADMIN_TABS[0];
    return (
      <header className="topbar admin-topbar">
        <div className="container topbar-inner">
          <div className="admin-brand">
            <Logo />
            <span className="ops-pill">
              <ShieldCheck size={13} strokeWidth={2.4} /> Operations
            </span>
          </div>
          <div className="topbar-actions">
            <Link href="/" className="text-link admin-storefront-link">
              View storefront <ArrowUpRight size={15} />
            </Link>
            {!loading && user?.role === "admin" && (
              <>
                <span className="topbar-user">{user.full_name}</span>
                <button className="btn btn-ghost btn-sm" onClick={handleSignOut} type="button">
                  <LogOut size={15} /> Sign out
                </button>
              </>
            )}
          </div>
        </div>
        <div className="admin-tabs-wrap">
          <nav className="container admin-tabs" aria-label="Operations sections">
            {ADMIN_TABS.map((tab) => {
              const active = activeTab.href === tab.href;
              return (
                <Link key={tab.href} href={tab.href} className={`admin-tab ${active ? "is-active" : ""}`}>
                  {tab.label}
                </Link>
              );
            })}
          </nav>
        </div>
      </header>
    );
  }

  return (
    <header className="topbar">
      <div className="container topbar-inner">
        <Logo />
        <nav className="desktop-nav" aria-label="Main navigation">
          <Link href="/catalog">Tools</Link>
          <Link href="/#how-it-works">How it works</Link>
          <Link href="/#distributors">For distributors</Link>
        </nav>
        <div className="topbar-actions">
          {!loading && user?.role === "customer" ? (
            <>
              <Link href="/dashboard" className="btn btn-dark btn-sm">
                <LayoutDashboard size={15} /> My dashboard
              </Link>
              <button className="icon-btn desktop-only" onClick={handleSignOut} type="button" aria-label="Sign out">
                <LogOut size={17} />
              </button>
            </>
          ) : !loading && user?.role === "admin" ? (
            <>
              <Link href="/admin" className="btn btn-dark btn-sm">
                <ShieldCheck size={15} /> Admin console
              </Link>
              <button className="icon-btn desktop-only" onClick={handleSignOut} type="button" aria-label="Sign out">
                <LogOut size={17} />
              </button>
            </>
          ) : (
            !isAuthPage && (
              <>
                <Link href="/login" className="text-link desktop-only">
                  Sign in
                </Link>
                <Link href="/apply" className="btn btn-primary btn-sm desktop-only">
                  Get a tool <ArrowUpRight size={15} />
                </Link>
              </>
            )
          )}
          <button
            className="icon-btn mobile-only"
            type="button"
            aria-label={open ? "Close menu" : "Open menu"}
            aria-expanded={open}
            onClick={() => setOpen((value) => !value)}
          >
            {open ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>
      </div>
      {open && (
        <div className="mobile-nav">
          <div className="container mobile-nav-inner">
            <Link href="/catalog">Tools</Link>
            <Link href="/#how-it-works">How it works</Link>
            <Link href="/#distributors">For distributors</Link>
            {user?.role === "customer" ? (
              <>
                <Link href="/dashboard">My dashboard</Link>
                <button type="button" onClick={handleSignOut}>
                  Sign out
                </button>
              </>
            ) : user?.role === "admin" ? (
              <>
                <Link href="/admin">Admin console</Link>
                <button type="button" onClick={handleSignOut}>
                  Sign out
                </button>
              </>
            ) : (
              <>
                <Link href="/login">Sign in</Link>
                <Link href="/apply" className="btn btn-primary">
                  Get a tool
                </Link>
              </>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
