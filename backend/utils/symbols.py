from __future__ import annotations


# Common user-entered variants/typos mapped to canonical NSE symbols.
SYMBOL_ALIASES = {
    "SBIIN": "SBIN",
    "SBI": "SBIN",
    "HDFC": "HDFCBANK",
    "ICICI": "ICICIBANK",
    "BHARTI": "BHARTIARTL",
    "AIRTEL": "BHARTIARTL",
    "ZOMATO": "ETERNAL",  # post-renaming market symbol
}


def normalize_symbol(symbol: str) -> str:
    raw = (symbol or "").strip().upper()
    return SYMBOL_ALIASES.get(raw, raw)

