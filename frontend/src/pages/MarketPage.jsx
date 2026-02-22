import { useEffect, useMemo, useState } from "react";

import CompanyLogo from "../components/CompanyLogo";
import api from "../services/api";

export default function MarketPage() {
  const [rows, setRows] = useState([]);
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const { data } = await api.get("/market/snapshot");
      setRows(data.data || []);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const filtered = useMemo(() => {
    const q = query.trim().toUpperCase();
    if (!q) return rows;
    return rows.filter((r) => r.symbol.includes(q));
  }, [rows, query]);

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-3xl font-bold">All Stocks Data</h1>
        <button className="rounded border px-3 py-2 text-sm" onClick={load} disabled={loading}>
          {loading ? "Refreshing..." : "Refresh"}
        </button>
      </div>

      <div className="glass flex items-center gap-3">
        <input
          className="w-full rounded border p-2"
          placeholder="Search symbol (e.g., RELIANCE, HDFCBANK)"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </div>

      <div className="overflow-auto glass">
        <table className="min-w-full text-sm">
          <thead>
            <tr className="text-left">
              <th>Symbol</th>
              <th>Price</th>
              <th>Change</th>
              <th>Change %</th>
              <th>Day High</th>
              <th>Day Low</th>
              <th>Volume</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((r) => (
              <tr key={r.symbol} className="border-t">
                <td>
                  <div className="flex items-center gap-2">
                    <CompanyLogo symbol={r.symbol} size="sm" />
                    <span>{r.symbol}</span>
                  </div>
                </td>
                <td>{r.price}</td>
                <td className={r.change >= 0 ? "text-green-600" : "text-red-600"}>{r.change}</td>
                <td className={r.change_pct >= 0 ? "text-green-600" : "text-red-600"}>{r.change_pct}%</td>
                <td>{r.day_high}</td>
                <td>{r.day_low}</td>
                <td>{r.volume.toLocaleString()}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <p className="text-xs text-slate-500">
        Default universe is NSE-focused. You can search by symbol to filter quickly.
      </p>
    </section>
  );
}
