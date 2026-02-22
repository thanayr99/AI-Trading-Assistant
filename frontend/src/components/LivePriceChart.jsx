import {
  Area,
  AreaChart,
  CartesianGrid,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

function PriceTooltip({ active, payload, label }) {
  if (!active || !payload || !payload.length) return null;
  const price = payload[0]?.value;
  return (
    <div className="rounded-xl border border-white/20 bg-slate-900/80 px-3 py-2 text-xs shadow-2xl backdrop-blur">
      <p className="text-slate-300">{label}</p>
      <p className="font-semibold text-sky-300">Rs {Number(price).toFixed(2)}</p>
    </div>
  );
}

export default function LivePriceChart({ data }) {
  if (!data?.length) {
    return (
      <div className="flex h-full items-center justify-center rounded-xl border border-white/15 bg-slate-900/45 text-sm text-slate-300">
        Waiting for live ticks...
      </div>
    );
  }

  const values = data.map((d) => Number(d.price));
  const min = Math.min(...values);
  const max = Math.max(...values);
  const pad = Math.max((max - min) * 0.25, 0.5);
  const domain = [Math.floor((min - pad) * 100) / 100, Math.ceil((max + pad) * 100) / 100];
  const last = values[values.length - 1];

  return (
    <ResponsiveContainer width="100%" height="100%">
      <AreaChart data={data} margin={{ top: 10, right: 20, left: 5, bottom: 0 }}>
        <defs>
          <linearGradient id="priceFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#60a5fa" stopOpacity={0.4} />
            <stop offset="90%" stopColor="#60a5fa" stopOpacity={0.03} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke="rgba(148, 163, 184, 0.24)" />
        <XAxis dataKey="t" tick={{ fontSize: 10, fill: "#94a3b8" }} minTickGap={28} />
        <YAxis domain={domain} tick={{ fontSize: 11, fill: "#cbd5e1" }} width={56} />
        <Tooltip content={<PriceTooltip />} />
        <ReferenceLine y={last} stroke="#7dd3fc" strokeDasharray="4 4" />
        <Area
          type="monotone"
          dataKey="price"
          stroke="#7dd3fc"
          strokeWidth={2}
          fill="url(#priceFill)"
          dot={false}
          isAnimationActive={false}
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}
