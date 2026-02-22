import { useEffect, useState } from "react";

import StatCard from "../components/StatCard";
import api from "../services/api";

export default function AdminPage() {
  const [analytics, setAnalytics] = useState(null);
  const [aiStatus, setAiStatus] = useState(null);
  const [aiActionMsg, setAiActionMsg] = useState("");
  const [busy, setBusy] = useState(false);

  const load = async () => {
    const [a, s] = await Promise.all([
      api.get("/admin/analytics"),
      api.get("/ai/status"),
    ]);
    setAnalytics(a.data);
    setAiStatus(s.data);
  };

  useEffect(() => {
    load();
  }, []);

  const runAction = async (fn) => {
    setBusy(true);
    setAiActionMsg("");
    try {
      const res = await fn();
      setAiActionMsg(JSON.stringify(res.data));
      await load();
    } catch (err) {
      setAiActionMsg(err?.response?.data?.detail || "Action failed");
    } finally {
      setBusy(false);
    }
  };

  if (!analytics) return <p>Loading...</p>;

  return (
    <section className="space-y-6">
      <h1 className="text-3xl font-bold">Admin Dashboard</h1>
      <div className="grid gap-4 md:grid-cols-3">
        <StatCard title="Total Users" value={analytics.total_users} />
        <StatCard title="Total Trades" value={analytics.total_trades} />
        <StatCard title="Avg Trades/User" value={analytics.avg_trades_per_user} />
      </div>

      <div className="glass space-y-4">
        <h2 className="text-xl font-semibold text-blue-800">AI Runtime Control</h2>
        {aiStatus && (
          <div className="grid gap-3 md:grid-cols-3 text-sm">
            <p>Engine: <strong>{aiStatus.engine.running ? "Running" : "Stopped"}</strong></p>
            <p>Training: <strong>{aiStatus.training.running ? "Running" : "Stopped"}</strong></p>
            <p>Model: <strong>{aiStatus.artifacts.transformer_model_exists ? "Available" : "Missing"}</strong></p>
          </div>
        )}

        <div className="flex flex-wrap gap-2">
          <button disabled={busy} className="rounded bg-blue-600 px-3 py-2 text-sm text-white disabled:opacity-50" onClick={() => runAction(() => api.post("/ai/engine/start"))}>
            Start Engine
          </button>
          <button disabled={busy} className="rounded bg-blue-100 px-3 py-2 text-sm text-blue-800 disabled:opacity-50" onClick={() => runAction(() => api.post("/ai/engine/stop"))}>
            Stop Engine
          </button>
          <button disabled={busy} className="rounded bg-green-600 px-3 py-2 text-sm text-white disabled:opacity-50" onClick={() => runAction(() => api.post("/ai/training/start", null, { params: { quick: true } }))}>
            Start Quick Training
          </button>
          <button disabled={busy} className="rounded bg-green-100 px-3 py-2 text-sm text-green-800 disabled:opacity-50" onClick={() => runAction(() => api.post("/ai/training/start", null, { params: { quick: false } }))}>
            Start Full Training
          </button>
          <button disabled={busy} className="rounded bg-red-100 px-3 py-2 text-sm text-red-800 disabled:opacity-50" onClick={() => runAction(() => api.post("/ai/training/stop"))}>
            Stop Training
          </button>
          <button disabled={busy} className="rounded border px-3 py-2 text-sm disabled:opacity-50" onClick={load}>
            Refresh Status
          </button>
        </div>
        {aiActionMsg && <p className="rounded bg-slate-50 p-2 text-xs text-slate-700">{aiActionMsg}</p>}
      </div>
    </section>
  );
}
