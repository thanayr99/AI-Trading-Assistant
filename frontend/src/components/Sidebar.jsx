import { useEffect, useMemo, useState } from "react";
import { NavLink } from "react-router-dom";

const navItems = (stockSymbol) => [
  { label: "Dashboard", to: "/" },
  { label: "Market", to: "/market" },
  { label: "Stock", to: `/stock/${stockSymbol}` },
  { label: "Predictions", to: "/predictions" },
  { label: "Review Demo", to: "/review" },
  { label: "Trades", to: "/trades" },
  { label: "Admin", to: "/admin" },
];

export default function Sidebar({
  stockSymbol = "RELIANCE",
  mobileOpen = false,
  onCloseMobile = () => {},
}) {
  const [clock, setClock] = useState(() => new Date());

  useEffect(() => {
    const id = setInterval(() => setClock(new Date()), 1000);
    return () => clearInterval(id);
  }, []);

  const prettyTime = useMemo(
    () => clock.toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit", second: "2-digit" }),
    [clock],
  );
  const shortLabel = (label) => label.split(" ").map((w) => w[0]).join("").slice(0, 2).toUpperCase();

  const linkClass = ({ isActive }) =>
    `group flex items-center gap-3 rounded-xl px-3 py-2 text-sm transition ${
      isActive
        ? "bg-blue-100/80 text-blue-700 shadow-[0_8px_20px_rgba(59,130,246,0.2)]"
        : "text-slate-600 hover:bg-blue-50 hover:text-blue-700"
    }`;

  return (
    <>
      {mobileOpen && (
        <button
          aria-label="Close sidebar"
          className="fixed inset-0 z-40 bg-slate-900/20 backdrop-blur-[1px] lg:hidden"
          onClick={onCloseMobile}
        />
      )}
      <aside
        className={`app-content fixed top-[86px] z-50 h-[calc(100vh-86px)] w-64 border-r border-blue-100/80 bg-white/55 p-4 backdrop-blur-2xl transition-all duration-300 lg:z-10 ${
          mobileOpen ? "left-0" : "-left-80"
        } lg:left-0`}
      >
        <div className="glass mb-4 p-3">
          <p className="text-xs uppercase tracking-wide text-slate-500">Workspace</p>
          <p className="mt-1 text-base font-semibold text-slate-900">AI Trading Desk</p>
          <p className="mt-1 text-xs text-slate-500">Live + paper trading control panel</p>
        </div>
        <div className="glass mb-4 p-3">
          <p className="text-[11px] uppercase tracking-wide text-slate-500">Local Time</p>
          <p className="text-sm font-semibold text-slate-900">{prettyTime}</p>
        </div>
        <nav className="space-y-1">
          {navItems(stockSymbol).map((item) => (
            <NavLink key={item.to} to={item.to} className={linkClass} onClick={onCloseMobile}>
              <span className="inline-flex h-7 w-7 items-center justify-center rounded-lg border border-blue-200/80 bg-white/70 text-[11px] font-semibold text-blue-700">
                {shortLabel(item.label)}
              </span>
              <span>{item.label}</span>
            </NavLink>
          ))}
        </nav>
      </aside>
    </>
  );
}
