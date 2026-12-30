import type { Metadata } from "next";
import { Suspense } from "react";
import { CatalogBrowser } from "@/components/CatalogBrowser";

export const metadata: Metadata = {
  title: "Tools catalogue",
  description: "Browse productive assets available through Kora in Kigali: smartphones, e-motos, blenders, freezers, sewing machines and solar kits.",
};

export default function CatalogPage() {
  return (
    <div className="page catalog-page">
      <section className="page-hero">
        <div className="container">
          <p className="eyebrow">The pilot catalogue</p>
          <h1>
            Tools that <em>pay for themselves.</em>
          </h1>
          <p className="page-hero-lead">
            Pick the tool your business needs. Pay 10–20% today, then clear the rest in daily or weekly MoMo
            installments over 6–12 months.
          </p>
        </div>
      </section>
      <section className="catalog-body">
        <div className="container">
          <Suspense fallback={<div className="page-loading"><span className="spinner" /> Loading tools…</div>}>
            <CatalogBrowser />
          </Suspense>
        </div>
      </section>
    </div>
  );
}
