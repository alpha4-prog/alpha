import Link from "next/link";

export function Logo({ light = false, small = false }: { light?: boolean; small?: boolean }) {
  return (
    <Link href="/" className={`logo ${light ? "logo-light" : ""} ${small ? "logo-small" : ""}`} aria-label="Kora home">
      kora<span className="logo-dot">.</span>
    </Link>
  );
}
