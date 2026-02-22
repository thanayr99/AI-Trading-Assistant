import { useEffect, useState } from "react";

import CompanyLogo from "../components/CompanyLogo";
import api from "../services/api";

export default function PredictionHistoryPage() {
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
    api.get("/prediction-history").then((res) => setRows(res.data || []));
  }, []);

  const accuracy = rows.length
    ? ((rows.filter((r) => r.confidence_score === "High").length / rows.length) * 100).toFixed(1)
    : "0.0";

  return (
    <section className="space-y-4">
      <h1 className="text-3xl font-bold">Prediction History</h1>
      <p className="glass">Model confidence hit-rate proxy: {accuracy}%</p>
      <div className="overflow-auto glass">
        <table className="min-w-full text-sm">
          <thead>
            <tr className="text-left">
              <th>Symbol</th><th>Direction</th><th>Probability</th><th>Confidence</th><th>Risk</th><th>Time</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id} className="border-t">
                <td>
                  <div className="flex items-center gap-2">
                    <CompanyLogo symbol={r.symbol} size="sm" />
                    <span>{r.symbol}</span>
                  </div>
                </td>
                <td>{r.predicted_direction}</td>
                <td>{(r.probability * 100).toFixed(1)}%</td>
                <td>{r.confidence_score}</td>
                <td>{r.risk_level}</td>
                <td>{formatTime(r.created_at)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
