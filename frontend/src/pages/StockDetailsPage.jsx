import { useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";

import CompanyLogo from "../components/CompanyLogo";
import LivePriceChart from "../components/LivePriceChart";
import PredictionBox from "../components/PredictionBox";
import SentimentMeter from "../components/SentimentMeter";
import api from "../services/api";
import { connectPriceSocket } from "../services/websocket";

export default function StockDetailsPage() {
  const { symbol } = useParams();
  const navigate = useNavigate();
  const ticker = (symbol || "RELIANCE").toUpperCase();
  const [stockList, setStockList] = useState([]);
  const [customSymbol, setCustomSymbol] = useState("");

  const [prices, setPrices] = useState([]);
  const [prediction, setPrediction] = useState(null);
  const [sentiment, setSentiment] = useState(null);
  const [settings, setSettings] = useState(null);
  const [session, setSession] = useState(null);
  const [preview, setPreview] = useState(null);
  const [orderMsg, setOrderMsg] = useState("");
  const streamKeyRef = useRef(0);
  const [form, setForm] = useState({
    instrument_token: "",
    quantity: 1,
    order_type: "MARKET",
    transaction_type: "BUY",
    product: "D",
    validity: "DAY",
    price: 0,
    trigger_price: 0,
  });

  useEffect(() => {
    api.get("/market/universe").then((res) => setStockList(res.data?.symbols || [])).catch(() => {});
  }, []);

  const symbolOptions = useMemo(() => {
    const all = [...stockList];
    if (!all.includes(ticker)) all.unshift(ticker);
    return all;
  }, [stockList, ticker]);

  useEffect(() => {
    localStorage.setItem("active_stock_symbol", ticker);
  }, [ticker]);

  useEffect(() => {
    let ws;
    streamKeyRef.current += 1;
    const streamKey = streamKeyRef.current;
    const load = async () => {
      const [pred, sent, intraday, sessionRes] = await Promise.all([
        api.get(`/predict/${ticker}`).catch(() => ({ data: null })),
        api.get(`/sentiment/${ticker}`).catch(() => ({ data: null })),
        api.get(`/market/intraday/${ticker}`).catch(() => ({ data: { data: [] } })),
        api.get("/market/session-status").catch(() => ({ data: null })),
      ]);
      const s = await api.get("/trading/settings").catch(() => ({ data: null }));
      setPrediction(pred.data);
      setSentiment(sent.data);
      setSettings(s.data);
      setSession(sessionRes.data);
      setPrices((intraday.data?.data || []).filter((d) => Number.isFinite(Number(d?.price))));
      ws = connectPriceSocket(ticker, (data) => {
        if (streamKey !== streamKeyRef.current) return; // stale socket callback
        if (!data || String(data.symbol || "").toUpperCase() !== ticker) return; // ignore cross-symbol ticks
        const incoming = Number(data.price);
        if (!Number.isFinite(incoming)) return;
        setPrices((prev) => {
          const safePrev = prev.filter((p) => Number.isFinite(Number(p?.price)));
          const last = safePrev.length ? Number(safePrev[safePrev.length - 1].price) : null;
          // Drop abnormal jumps caused by noisy feed/fallback mismatches.
          if (last && last > 0 && Math.abs((incoming - last) / last) > 0.08) {
            return safePrev;
          }
          return [...safePrev.slice(-179), { t: new Date().toLocaleTimeString(), price: incoming }];
        });
        setForm((f) => ({ ...f, price: incoming }));
      });
    };
    load();
    return () => {
      streamKeyRef.current += 1;
      if (ws) ws.close();
    };
  }, [ticker]);

  const canSubmit = useMemo(() => form.quantity > 0 && form.instrument_token.trim().length > 0, [form]);

  const placeOrder = async (e) => {
    e.preventDefault();
    setOrderMsg("");
    const res = await api.post("/place-order", {
      ...form,
      quantity: Number(form.quantity),
      price: Number(form.price),
      trigger_price: Number(form.trigger_price),
    });
    setOrderMsg(`Order ${res.data.status}. Mode: ${res.data.paper_mode ? "PAPER" : "LIVE"}`);
  };

  const previewOrder = async () => {
    setOrderMsg("");
    const res = await api.post("/order-preview", {
      ...form,
      quantity: Number(form.quantity),
      price: Number(form.price),
      trigger_price: Number(form.trigger_price),
    });
    setPreview(res.data);
  };

  const toggleMode = async () => {
    if (!settings) return;
    const res = await api.post("/trading/settings", { paper_mode: !settings.paper_mode });
    setSettings(res.data);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <CompanyLogo symbol={ticker} size="lg" />
          <h1 className="text-3xl font-bold">{ticker}</h1>
        </div>
        <div className="flex items-center gap-2">
          <label className="text-sm text-slate-600">Select Stock</label>
          <select
            className="rounded border border-blue-200 bg-white px-3 py-2 text-sm"
            value={ticker}
            onChange={(e) => navigate(`/stock/${e.target.value}`)}
          >
            {symbolOptions.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
          <input
            className="rounded border border-blue-200 bg-white px-3 py-2 text-sm"
            placeholder="Any NSE symbol"
            value={customSymbol}
            onChange={(e) => setCustomSymbol(e.target.value.toUpperCase())}
          />
          <button
            className="rounded border px-3 py-2 text-sm"
            onClick={() => customSymbol.trim() && navigate(`/stock/${customSymbol.trim().toUpperCase()}`)}
          >
            Go
          </button>
        </div>
      </div>
      <div className="glass h-80">
        <LivePriceChart data={prices} />
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <PredictionBox prediction={prediction} />
        <SentimentMeter sentiment={sentiment} />
      </div>

      <div className="glass flex flex-wrap items-center gap-3 text-sm">
        <p>
          Trading Mode:{" "}
          <strong className={settings?.paper_mode ? "text-amber-700" : "text-green-700"}>
            {settings?.paper_mode ? "PAPER" : "LIVE"}
          </strong>
        </p>
        <button className="rounded border px-3 py-1" onClick={toggleMode}>
          Switch to {settings?.paper_mode ? "LIVE" : "PAPER"}
        </button>
        <p>
          Market:{" "}
          <strong className={session?.market_open ? "text-green-700" : "text-red-700"}>
            {session?.market_open ? "OPEN" : "CLOSED"}
          </strong>
        </p>
        {!session?.market_open && session?.opens_at && (
          <p className="text-slate-600">Next Open: {new Date(session.opens_at).toLocaleString()}</p>
        )}
        {!settings?.broker_configured && <p className="text-red-600">Broker keys missing for live mode.</p>}
      </div>

      <form onSubmit={placeOrder} className="glass grid gap-3 md:grid-cols-4">
        <input
          className="rounded border p-2 md:col-span-4"
          placeholder="Instrument Token (required by Upstox, e.g. NSE_EQ|INE002A01018)"
          value={form.instrument_token}
          onChange={(e) => setForm((f) => ({ ...f, instrument_token: e.target.value }))}
        />
        <input className="rounded border p-2" type="number" min="1" value={form.quantity} onChange={(e) => setForm((f) => ({ ...f, quantity: e.target.value }))} />
        <select className="rounded border p-2" value={form.order_type} onChange={(e) => setForm((f) => ({ ...f, order_type: e.target.value }))}>
          <option value="MARKET">Market</option>
          <option value="LIMIT">Limit</option>
          <option value="STOP_LOSS">Stop-loss</option>
        </select>
        <select className="rounded border p-2" value={form.transaction_type} onChange={(e) => setForm((f) => ({ ...f, transaction_type: e.target.value }))}>
          <option value="BUY">Buy</option>
          <option value="SELL">Sell</option>
        </select>
        <input className="rounded border p-2" type="number" min="0" step="0.1" value={form.price} onChange={(e) => setForm((f) => ({ ...f, price: e.target.value }))} />
        <input className="rounded border p-2" type="number" min="0" step="0.1" value={form.trigger_price} onChange={(e) => setForm((f) => ({ ...f, trigger_price: e.target.value }))} />
        <button type="button" disabled={!canSubmit} className="rounded border px-4 py-2 disabled:opacity-50" onClick={previewOrder}>Preview</button>
        <button disabled={!canSubmit} className="rounded bg-blue-600 px-4 py-2 text-white disabled:opacity-50">Place Order</button>
      </form>

      {preview && (
        <div className="glass text-sm">
          <p><strong>Order Preview</strong></p>
          <p>Mode: {preview.brokerage_mode}</p>
          <p>Estimated Notional: Rs {preview.estimated_notional}</p>
          {preview.warning && <p className="text-amber-700">{preview.warning}</p>}
        </div>
      )}
      {orderMsg && <div className="glass text-sm">{orderMsg}</div>}
    </div>
  );
}
