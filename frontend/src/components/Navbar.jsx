import { useEffect, useMemo, useState } from "react";
import { NavLink, useLocation, useNavigate } from "react-router-dom";

import { clearToken } from "../services/auth";

export default function Navbar() {
  const navigate = useNavigate();
  const location = useLocation();
  const [stockSymbol, setStockSymbol] = useState("RELIANCE");
  const [expanded, setExpanded] = useState(false);

  useEffect(() => {
    const val = localStorage.getItem("active_stock_symbol");
    if (val) setStockSymbol(val.toUpperCase());
  }, [location.pathname]);

  const items = useMemo(
    () => [
      { label: "Dashboard", to: "/" },
      { label: "Market", to: "/market" },
      { label: "Stock", to: `/stock/${stockSymbol}` },
      { label: "Predictions", to: "/predictions" },
      { label: "Review Demo", to: "/review" },
      { label: "Trades", to: "/trades" },
      { label: "Admin", to: "/admin" },
    ],
    [stockSymbol],
  );

  const linkClass = ({ isActive }) =>
    `rounded-xl px-3 py-1.5 whitespace-nowrap transition ${
      isActive
        ? "bg-blue-100/80 text-blue-700 shadow-[0_8px_20px_rgba(59,130,246,0.2)]"
        : "text-slate-600 hover:bg-blue-50 hover:text-blue-700"
    }`;

  const logout = () => {
    clearToken();
    navigate("/login");
  };

  return (
    <nav className="app-content sticky top-0 z-40 pt-3">
      <div className="mx-auto flex max-w-7xl justify-center px-4">
        <div
          className={`glass island-nav w-full max-w-5xl transition-all duration-300 ${expanded ? "py-2" : "py-1.5"}`}
          onMouseEnter={() => setExpanded(true)}
          onMouseLeave={() => setExpanded(false)}
        >
          <div className="flex items-center justify-between gap-3 px-2">
            <div className="flex min-w-0 items-center gap-2">
              <div className="truncate text-base font-bold tracking-wide text-slate-900">AI Trading Assistant</div>
            </div>
            <div className={`hidden items-center gap-2 text-sm md:flex ${expanded ? "opacity-100" : "opacity-95"}`}>
              {items.map((item) => (
                <NavLink key={item.to} className={linkClass} to={item.to}>
                  {item.label}
                </NavLink>
              ))}
            </div>
            <button className="rounded bg-blue-600 px-3 py-1 text-white" onClick={logout}>Logout</button>
          </div>
        </div>
      </div>
    </nav>
  );
}
