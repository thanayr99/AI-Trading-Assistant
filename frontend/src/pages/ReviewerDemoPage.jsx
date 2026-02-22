import { useEffect, useMemo, useState } from "react";

import CompanyLogo from "../components/CompanyLogo";
import api from "../services/api";

const DEFAULT_SYMBOL = "RELIANCE";

function DemoCard({ title, value, note }) {
  return (
    <div className="glass">
      <p className="text-xs uppercase tracking-wide text-blue-500">{title}</p>
      <p className="mt-2 text-2xl font-semibold text-blue-800">{value}</p>
      {note && <p className="mt-1 text-xs text-slate-500">{note}</p>}
    </div>
  );
}

export default function ReviewerDemoPage() {
  const [symbol, setSymbol] = useState(DEFAULT_SYMBOL);
  const [symbols, setSymbols] = useState([DEFAULT_SYMBOL]);
  const [customSymbol, setCustomSymbol] = useState("");
  const [targetDate, setTargetDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [targetTime, setTargetTime] = useState(() => {
    const now = new Date();
    const hh = String(now.getHours()).padStart(2, "0");
    const mm = String(now.getMinutes()).padStart(2, "0");
    return `${hh}:${mm}`;
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [prediction, setPrediction] = useState(null);
  const [sentiment, setSentiment] = useState(null);
  const [snapshot, setSnapshot] = useState(null);
  const [backtest, setBacktest] = useState(null);
  const [historyRows, setHistoryRows] = useState([]);
  const [aiStatus, setAiStatus] = useState(null);

  const formatTime = (value) => {
    if (!value) return "-";
    const hasZone = /z$/i.test(value) || /[+-]\d{2}:\d{2}$/.test(value);
    const iso = hasZone ? value : `${value}Z`; // backend naive timestamps are UTC
    const dt = new Date(iso);
    if (Number.isNaN(dt.getTime())) return value;
    return dt.toLocaleString("en-IN", { timeZone: "Asia/Kolkata" });
  };

  const ensureSymbolInList = (nextSymbol) => {
    const normalized = String(nextSymbol || "").trim().toUpperCase();
    if (!normalized) return;
    setSymbols((prev) => (prev.includes(normalized) ? prev : [normalized, ...prev]));
  };

  const refresh = async (selectedSymbol = symbol) => {
    const normalizedSymbol = String(selectedSymbol || "").trim().toUpperCase();
    if (!normalizedSymbol) return;
    setLoading(true);
    setError("");
    setPrediction(null);
    setSentiment(null);
    setSnapshot(null);
    setBacktest(null);
    try {
      const targetDateTime = `${targetDate}T${targetTime}:00`;
      const transformerPrediction = await api
        .get(`/predict-transformer/${normalizedSymbol}`, { params: { target_time: targetDateTime } })
        .catch(() => null);
      const [predRes, sentRes, snapRes, backtestRes, histRes] = await Promise.all([
        transformerPrediction
          ? Promise.resolve({ data: transformerPrediction.data })
          : api.get(`/predict/${normalizedSymbol}`, { params: { target_time: targetDateTime } }),
        api.get(`/sentiment/${normalizedSymbol}`),
        api.get(`/market/snapshot`, { params: { symbols: normalizedSymbol } }),
        api.get(`/backtest/${normalizedSymbol}`).catch(() => ({ data: null })),
        api.get("/prediction-history").catch(() => ({ data: [] })),
      ]);
      const aiRes = await api.get("/ai/status").catch(() => ({ data: null }));

      setPrediction(predRes.data);
      setSentiment(sentRes.data);
      setSnapshot((snapRes.data?.data || [])[0] || null);
      setBacktest(backtestRes.data);
      setHistoryRows((histRes.data || []).slice(0, 8));
      setAiStatus(aiRes.data);
    } catch (err) {
      setError(err?.response?.data?.detail || "Failed to load demo data");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    api
      .get("/market/universe")
      .then((res) => {
        const list = (res.data?.symbols || []).map((s) => String(s).toUpperCase());
        if (list.length) {
          setSymbols(list);
          if (!list.includes(symbol)) {
            setSymbol(list[0]);
            refresh(list[0]);
            return;
          }
        }
        refresh(symbol);
      })
      .catch(() => refresh(symbol));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const confidencePct = useMemo(() => {
    if (!prediction?.probability) return "0.0";
    return (prediction.probability * 100).toFixed(1);
  }, [prediction]);

  return (
    <section className="space-y-5">
      <div className="glass">
        <h1 className="text-3xl font-bold text-blue-800">Reviewer Demo</h1>
        <p className="mt-2 text-sm text-slate-600">
          Live system preview for model output, sentiment, market snapshot, and backtest metrics.
        </p>
        <p className="mt-1 text-xs text-slate-500">
          This platform provides AI-based predictions for educational purposes only. No profit guarantee.
        </p>
        {aiStatus && (
          <p className="mt-2 text-xs text-slate-500">
            AI Engine: <strong>{aiStatus.engine.running ? "Running" : "Stopped"}</strong> | Training:{" "}
            <strong>{aiStatus.training.running ? "Running" : "Stopped"}</strong> | Model File:{" "}
            <strong>{aiStatus.artifacts.transformer_model_exists ? "Available" : "Missing"}</strong>
          </p>
        )}
      </div>

      <div className="glass flex flex-wrap items-center gap-3">
        <label className="text-sm font-medium text-blue-800">Symbol</label>
        <CompanyLogo symbol={symbol} size="sm" />
        <select
          className="rounded border border-blue-200 bg-white px-3 py-2"
          value={symbol}
          onChange={(e) => {
            const val = e.target.value;
            setSymbol(val);
            refresh(val);
          }}
        >
          {symbols.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
        <input
          className="rounded border border-blue-200 bg-white px-3 py-2"
          placeholder="Any NSE symbol"
          value={customSymbol}
          onChange={(e) => setCustomSymbol(e.target.value.toUpperCase())}
        />
        <button
          className="rounded border px-3 py-2 text-sm"
          onClick={() => {
            const manual = customSymbol.trim().toUpperCase();
            if (!manual) return;
            ensureSymbolInList(manual);
            setSymbol(manual);
            refresh(manual);
          }}
          disabled={loading}
        >
          Use
        </button>
        <label className="text-sm font-medium text-blue-800">Date</label>
        <input
          type="date"
          className="rounded border border-blue-200 bg-white px-3 py-2"
          value={targetDate}
          onChange={(e) => setTargetDate(e.target.value)}
        />
        <label className="text-sm font-medium text-blue-800">Time</label>
        <input
          type="time"
          className="rounded border border-blue-200 bg-white px-3 py-2"
          value={targetTime}
          onChange={(e) => setTargetTime(e.target.value)}
        />
        <button
          className="rounded bg-blue-600 px-3 py-2 text-sm text-white"
          onClick={() => {
            const manual = customSymbol.trim().toUpperCase();
            const active = manual || symbol;
            ensureSymbolInList(active);
            if (manual && manual !== symbol) {
              setSymbol(manual);
            }
            refresh(active);
          }}
          disabled={loading}
        >
          {loading ? "Refreshing..." : "Refresh"}
        </button>
      </div>

      {error && <div className="rounded border border-red-200 bg-red-50 p-3 text-sm text-red-700">{error}</div>}

      <div className="grid gap-4 md:grid-cols-5">
        <DemoCard
          title="Prediction"
          value={prediction?.prediction || "-"}
          note={`Symbol: ${symbol} | For: ${prediction?.predicted_for ? formatTime(prediction.predicted_for) : "-"} | Source: ${prediction?.model_source || "random_forest"}`}
        />
        <DemoCard title="Probability Up" value={`${confidencePct}%`} note={`Confidence: ${prediction?.confidence || "-"}`} />
        <DemoCard
          title="Predicted Amount"
          value={prediction?.expected_change_amount != null ? `Rs ${prediction.expected_change_amount}` : "-"}
          note={`Current: ${prediction?.current_price ?? "-"} | Predicted: ${prediction?.predicted_price ?? "-"}`}
        />
        <DemoCard title="Risk Level" value={prediction?.risk_level || "-"} note="Model output risk tag" />
        <DemoCard title="Sentiment" value={sentiment?.label || "-"} note={`Score: ${sentiment?.score ?? "-"}`} />
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="glass">
          <h2 className="text-lg font-semibold text-blue-800">Market Snapshot</h2>
          <div className="mt-3 text-sm">
            <p>Price: <strong>{snapshot?.price ?? "-"}</strong></p>
            <p>Change: <strong className={(snapshot?.change ?? 0) >= 0 ? "text-green-600" : "text-red-600"}>{snapshot?.change ?? "-"}</strong></p>
            <p>Change %: <strong className={(snapshot?.change_pct ?? 0) >= 0 ? "text-green-600" : "text-red-600"}>{snapshot?.change_pct ?? "-"}%</strong></p>
            <p>Volume: <strong>{snapshot?.volume?.toLocaleString?.() ?? "-"}</strong></p>
          </div>
        </div>

        <div className="glass">
          <h2 className="text-lg font-semibold text-blue-800">Backtest Summary</h2>
          <div className="mt-3 text-sm">
            <p>Accuracy: <strong>{backtest?.accuracy ?? "-"}</strong></p>
            <p>Win rate: <strong>{backtest?.win_rate ?? "-"}</strong></p>
            <p>Max drawdown: <strong>{backtest?.max_drawdown ?? "-"}%</strong></p>
            <p>Profit simulation: <strong>{backtest?.profit_simulation ?? "-"}%</strong></p>
          </div>
        </div>
      </div>

      <div className="glass overflow-auto">
        <h2 className="mb-3 text-lg font-semibold text-blue-800">Recent Predictions</h2>
        <table className="min-w-full text-sm">
          <thead>
            <tr className="text-left">
              <th>Symbol</th>
              <th>Direction</th>
              <th>Probability</th>
              <th>Confidence</th>
              <th>Risk</th>
              <th>Time</th>
            </tr>
          </thead>
          <tbody>
            {historyRows.map((row) => (
              <tr key={row.id} className="border-t">
                <td>
                  <div className="flex items-center gap-2">
                    <CompanyLogo symbol={row.symbol} size="sm" />
                    <span>{row.symbol}</span>
                  </div>
                </td>
                <td>{row.predicted_direction}</td>
                <td>{((row.probability || 0) * 100).toFixed(1)}%</td>
                <td>{row.confidence_score}</td>
                <td>{row.risk_level}</td>
                <td>{row.created_at ? formatTime(row.created_at) : "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
