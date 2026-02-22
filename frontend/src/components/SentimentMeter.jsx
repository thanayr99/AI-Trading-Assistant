export default function SentimentMeter({ sentiment }) {
  if (!sentiment) return null;
  const pct = Math.round(sentiment.score * 100);

  return (
    <div className="glass">
      <h3 className="mb-3 text-lg font-semibold text-slate-100">Market Sentiment</h3>
      <div className="h-3 w-full rounded-full bg-slate-700/70">
        <div className="h-3 rounded-full bg-gradient-to-r from-indigo-400 to-sky-400" style={{ width: `${pct}%` }} />
      </div>
      <p className="mt-2 text-sm">{sentiment.label} ({pct}%)</p>
    </div>
  );
}
