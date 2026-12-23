import { Link } from "../../router";
import type { CSSProperties } from "react";

export default function Logo({ to = "/", style, className = "" }: { to?: string; style?: CSSProperties; className?: string }) {
  return (
    <Link to={to} className={`logo ${className}`} style={style} aria-label="Twodots home">
      <span className="logo-mark" aria-hidden="true">2·</span>Twodots
    </Link>
  );
}
