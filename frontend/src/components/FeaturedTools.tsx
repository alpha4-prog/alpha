"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ArrowRight, RefreshCw } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import type { Asset } from "@/lib/types";
import { AssetCard } from "./AssetCard";

export function FeaturedTools() {
  const [assets, setAssets] = useState<Asset[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    api
      .getAssets({ featured: true })
      .then((res) => {
        if (active) setAssets(res.assets.slice(0, 4));
      })
      .catch((err) => {
        if (active) setError(err instanceof ApiError ? err.message : "Could not load tools.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [reloadKey]);

  return (
    <div>
      {loading && (
        <div className="asset-grid">
          {[0, 1, 2, 3].map((item) => (
            <div className="asset-card asset-skeleton" key={item}>
              <div className="skeleton-media shimmer" />
              <div className="asset-body">
                <div className="skeleton-line shimmer" style={{ width: "62%" }} />
                <div className="skeleton-line shimmer" style={{ width: "92%" }} />
                <div className="skeleton-line shimmer" style={{ width: "44%" }} />
              </div>
            </div>
          ))}
        </div>
      )}

      {!loading && error && (
        <div className="inline-error">
          <p>{error}</p>
          <button className="btn btn-ghost btn-sm" type="button" onClick={() => setReloadKey((value) => value + 1)}>
            <RefreshCw size={15} /> Try again
          </button>
        </div>
      )}

      {!loading && !error && (
        <>
          <div className="asset-grid">
            {assets.map((asset) => (
              <AssetCard key={asset.id} asset={asset} />
            ))}
          </div>
          <div className="center-cta">
            <Link href="/catalog" className="btn btn-dark btn-lg">
              See all tools <ArrowRight size={17} />
            </Link>
          </div>
        </>
      )}
    </div>
  );
}
