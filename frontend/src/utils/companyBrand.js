const SYMBOL_DOMAIN = {
  RELIANCE: "ril.com",
  TCS: "tcs.com",
  INFY: "infosys.com",
  HDFCBANK: "hdfcbank.com",
  ICICIBANK: "icicibank.com",
  SBIN: "sbi.co.in",
  LT: "larsentoubro.com",
  ITC: "itcportal.com",
  BHARTIARTL: "airtel.in",
  AXISBANK: "axisbank.com",
  HINDUNILVR: "hindustanunilever.com",
  ETERNAL: "eternalgroup.com",
  ZOMATO: "zomato.com",
};

const SYMBOL_LOCAL_LOGO = {
  RELIANCE: "/logos/reliance.svg",
  TCS: "/logos/tcs.svg",
  INFY: "/logos/infy.svg",
  HDFCBANK: "/logos/hdfcbank.svg",
  ICICIBANK: "/logos/icicibank.svg",
  SBIN: "/logos/sbin.svg",
  LT: "/logos/lt.svg",
  ITC: "/logos/itc.svg",
  BHARTIARTL: "/logos/bhartiartl.svg",
  AXISBANK: "/logos/axisbank.svg",
  HINDUNILVR: "/logos/hindunilvr.svg",
  ETERNAL: "/logos/eternal.svg",
  ZOMATO: "/logos/zomato.svg",
};

export function symbolToLogoUrl(symbol) {
  const normalized = String(symbol || "").toUpperCase().trim();
  const domain = SYMBOL_DOMAIN[normalized];
  if (!domain) return null;
  return `https://logo.clearbit.com/${domain}`;
}

export function symbolToLocalLogoUrl(symbol) {
  const normalized = String(symbol || "").toUpperCase().trim();
  return SYMBOL_LOCAL_LOGO[normalized] || null;
}

export function symbolInitials(symbol) {
  const text = String(symbol || "").toUpperCase().replace(/[^A-Z]/g, "");
  if (!text) return "ST";
  return text.slice(0, 2);
}
