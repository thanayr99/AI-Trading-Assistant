export default function StatCard({ title, value, tone = "mint" }) {
  return (
    <div className="glass">
      <p className="text-xs uppercase tracking-wide text-slate-300">{title}</p>
      <p className={`mt-2 text-2xl font-semibold ${tone === "coral" ? "text-red-600" : "text-sky-300"}`}>{value}</p>
    </div>
  );
}
