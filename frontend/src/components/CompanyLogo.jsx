import { useMemo, useState } from "react";

import { symbolInitials, symbolToLocalLogoUrl, symbolToLogoUrl } from "../utils/companyBrand";

export default function CompanyLogo({ symbol, size = "md", className = "" }) {
  const [failedIndex, setFailedIndex] = useState(0);
  const localLogo = useMemo(() => symbolToLocalLogoUrl(symbol), [symbol]);
  const remoteLogo = useMemo(() => symbolToLogoUrl(symbol), [symbol]);
  const initials = useMemo(() => symbolInitials(symbol), [symbol]);
  const logoSources = useMemo(
    () => [localLogo, remoteLogo].filter(Boolean),
    [localLogo, remoteLogo],
  );
  const activeLogo = logoSources[failedIndex] || null;

  const sizeClass =
    size === "sm" ? "h-6 w-6 text-[10px]" : size === "lg" ? "h-12 w-12 text-sm" : "h-8 w-8 text-xs";

  if (!activeLogo) {
    return (
      <div
        className={`inline-flex ${sizeClass} items-center justify-center rounded-lg border border-white/25 bg-slate-800/70 font-semibold text-sky-300 ${className}`}
        aria-label={symbol}
      >
        {initials}
      </div>
    );
  }

  return (
    <img
      src={activeLogo}
      alt={`${symbol} logo`}
      className={`inline-block ${sizeClass} rounded-lg border border-white/20 bg-white/90 object-contain p-0.5 ${className}`}
      onError={() => setFailedIndex((n) => n + 1)}
      loading="lazy"
      referrerPolicy="no-referrer"
    />
  );
}
