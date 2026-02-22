import { useEffect, useState } from "react";

import StatCard from "../components/StatCard";
import api from "../services/api";

export default function DashboardPage() {
  const [portfolio, setPortfolio] = useState(null);
  const [prediction, setPrediction] = useState(null);

  useEffect(() => {
    const load = async () => {
      const [p, pred] = await Promise.all([
        api.get("/portfolio"),
        api.get("/predict/RELIANCE").catch(() => ({ data: null })),
      ]);
      setPortfolio(p.data);
      setPrediction(pred.data);
    };
    load();
  }, []);

  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold">Dashboard</h1>
      {portfolio && (
        <div className="grid gap-4 md:grid-cols-3">
          <StatCard title="Total Investment" value={`Rs ${portfolio.total_investment}`} />
          <StatCard title="Total PnL" value={`Rs ${portfolio.total_pnl}`} tone={portfolio.total_pnl >= 0 ? "mint" : "coral"} />
          <StatCard title="Open Positions" value={portfolio.positions} />
        </div>
      )}
      {prediction && (
        <div className="glass">
          <h2 className="text-xl font-semibold">Prediction Highlight</h2>
          <p className="mt-2">{prediction.symbol}: <strong>{prediction.prediction}</strong> ({(prediction.probability * 100).toFixed(1)}%)</p>
        </div>
      )}
    </div>
  );
}
