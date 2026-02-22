import { useEffect, useState } from "react";

import CompanyLogo from "../components/CompanyLogo";
import api from "../services/api";

export default function TradeHistoryPage() {
  const [rows, setRows] = useState([]);

  const formatTime = (value) => {
    if (!value) return "-";
    const hasZone = /z$/i.test(value) || /[+-]\d{2}:\d{2}$/.test(value);
    const iso = hasZone ? value : `${value}Z`; // backend naive datetime is UTC
    const dt = new Date(iso);
    if (Number.isNaN(dt.getTime())) return value;
    return dt.toLocaleString("en-IN", { timeZone: "Asia/Kolkata" });
  };

  useEffect(() => {
    api.get("/order-history").then((res) => setRows(res.data || []));
  }, []);

  return (
    <section className="space-y-4">
      <h1 className="text-3xl font-bold">Trade History</h1>
      <div className="overflow-auto glass">
        <table className="min-w-full text-sm">
          <thead>
            <tr className="text-left">
              <th>Symbol</th><th>Qty</th><th>Type</th><th>Side</th><th>Price</th><th>Status</th><th>Time</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.order_id || r.id || `${r.symbol}-${r.order_timestamp || ""}`} className="border-t">
                <td>
                  <div className="flex items-center gap-2">
                    <CompanyLogo symbol={r.tradingsymbol || r.symbol || r.instrument_token} size="sm" />
                    <span>{r.tradingsymbol || r.symbol || r.instrument_token}</span>
                  </div>
                </td>
                <td>{r.quantity}</td>
                <td>{r.order_type}</td>
                <td>{r.transaction_type || "-"}</td>
                <td>{r.price}</td>
                <td>{r.status}</td>
                <td>{r.order_timestamp ? formatTime(r.order_timestamp) : formatTime(r.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
