"use client";

import { useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { RefreshCw, Search, X } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import type { Asset } from "@/lib/types";
import { CATEGORIES } from "@/lib/quote";
import { AssetCard } from "./AssetCard";

export function CatalogBrowser() {
  const searchParams = useSearchParams();
  const initialCategory = searchParams.get("category") ?? "all";
  const [category, setCategory] = useState(CATEGORIES.some((item) => item.value === initialCategory) ? initialCategory : "all");
  const [search, setSearch] = useState("");
  const [assets, setAssets] = useState<Asset[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    const timer = window.setTimeout(() => {
      api
        .getAssets({ category, search: search.trim() || undefined })
        .then((res) => {
          if (active) setAssets(res.assets);
        })
        .catch((err) => {
          if (active) setError(err instanceof ApiError ? err.message : "Could not load the catalogue.");
        })
        .finally(() => {
          if (active) setLoading(false);
        });
    }, search ? 250 : 0);
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [category, search, reloadKey]);

  return (
    <>
      <div className="catalog-toolbar">
        <div className="chip-row" role="group" aria-label="Filter by category">
          {CATEGORIES.map((item) => (
            <button
              key={item.value}
              type="button"
              className={`chip ${category === item.value ? "is-active" : ""}`}
              aria-pressed={category === item.value}
              onClick={() => setCategory(item.value)}
            >
              {item.label}
            </button>
          ))}
        </div>
        <label className="search-box">
          <Search size={17} />
          <input
            type="search"
            placeholder="Search tools, e.g. freezer"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            aria-label="Search tools"
          />
          {search && (
            <button type="button" onClick={() => setSearch("")} aria-label="Clear search">
              <X size={15} />
            </button>
          )}
        </label>
      </div>

      <div className="catalog-meta">
        <span>
          {loading ? "Loading tools…" : `${assets.length} ${assets.length === 1 ? "tool" : "tools"} available`}
        </span>
        <span>All prices in RWF · Installments shown from the default plan</span>
      </div>

      {loading && (
        <div className="asset-grid">
          {[0, 1, 2, 3, 4, 5].map((item) => (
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

      {!loading && !error && assets.length === 0 && (
        <div className="empty-state">
          <h3>No tools match that search.</h3>
          <p>Try another word, or clear the filters to see the full pilot catalogue.</p>
          <button
            className="btn btn-dark"
            type="button"
            onClick={() => {
              setCategory("all");
              setSearch("");
            }}
          >
            Clear filters
          </button>
        </div>
      )}

      {!loading && !error && assets.length > 0 && (
        <div className="asset-grid">
          {assets.map((asset) => (
            <AssetCard key={asset.id} asset={asset} />
          ))}
        </div>
      )}
    </>
  );
}
