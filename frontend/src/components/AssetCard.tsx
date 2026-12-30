import Link from "next/link";
import { ArrowUpRight, LockKeyhole, Users } from "lucide-react";
import type { Asset } from "@/lib/types";
import { formatRwf } from "@/lib/formatters";
import { CATEGORY_LABELS } from "@/lib/quote";

export function AssetCard({ asset }: { asset: Asset }) {
  const outOfStock = asset.units_in_stock <= 0;
  return (
    <article className={`asset-card ${outOfStock ? "is-out" : ""}`}>
      <Link href={`/catalog/${asset.slug}`} className="asset-card-link" aria-label={`View ${asset.name}`}>
        <div className="asset-media">
          <img src={asset.image_url} alt={asset.name} loading="lazy" />
          <span className="asset-cat">{CATEGORY_LABELS[asset.category] ?? asset.category}</span>
          <span className={`asset-shield ${asset.is_digital ? "is-digital" : "is-guarantor"}`}>
            {asset.is_digital ? <LockKeyhole size={12} strokeWidth={2.4} /> : <Users size={12} strokeWidth={2.4} />}
            {asset.is_digital ? "Remote lock" : "Guarantor-backed"}
          </span>
          <span className={`asset-stock ${outOfStock ? "is-empty" : ""}`}>
            {outOfStock ? "Out of stock" : asset.units_in_stock <= 2 ? `Only ${asset.units_in_stock} left` : `${asset.units_in_stock} in stock`}
          </span>
        </div>
        <div className="asset-body">
          <div className="asset-title-row">
            <h3>{asset.name}</h3>
            <span className="asset-arrow" aria-hidden="true">
              <ArrowUpRight size={18} />
            </span>
          </div>
          <p className="asset-tagline">{asset.tagline}</p>
          <div className="asset-price-row">
            <div>
              <span className="asset-price">{formatRwf(asset.cash_price)}</span>
              <span className="asset-price-note">cash price</span>
            </div>
            <div className="asset-install">
              <span>from</span>
              <strong>{formatRwf(asset.from_daily)}</strong>
              <span>/ day</span>
            </div>
          </div>
        </div>
      </Link>
    </article>
  );
}
