import { Navigate } from "react-router-dom";

import { useAuth } from "./hooks/useAuth";
import Navbar from "./components/Navbar";
import ProtectedRoute from "./components/ProtectedRoute";
import AdminPage from "./pages/AdminPage";
import DashboardPage from "./pages/DashboardPage";
import LoginRegisterPage from "./pages/LoginRegisterPage";
import MarketPage from "./pages/MarketPage";
import PredictionHistoryPage from "./pages/PredictionHistoryPage";
import ReviewerDemoPage from "./pages/ReviewerDemoPage";
import StockDetailsPage from "./pages/StockDetailsPage";
import TradeHistoryPage from "./pages/TradeHistoryPage";
import { Route, Routes } from "react-router-dom";

function App() {
  const { token } = useAuth();

  return (
    <div className="app-shell">
      {token && <Navbar />}
      <main className="app-content mx-auto max-w-7xl px-4 pb-6 pt-4">
        <Routes>
          <Route path="/login" element={<LoginRegisterPage />} />

          <Route
            path="/"
            element={
              <ProtectedRoute>
                <DashboardPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/stock/:symbol"
            element={
              <ProtectedRoute>
                <StockDetailsPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/market"
            element={
              <ProtectedRoute>
                <MarketPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/predictions"
            element={
              <ProtectedRoute>
                <PredictionHistoryPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/review"
            element={
              <ProtectedRoute>
                <ReviewerDemoPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/trades"
            element={
              <ProtectedRoute>
                <TradeHistoryPage />
              </ProtectedRoute>
            }
          />
          <Route
            path="/admin"
            element={
              <ProtectedRoute>
                <AdminPage />
              </ProtectedRoute>
            }
          />
          <Route path="*" element={<Navigate to={token ? "/" : "/login"} replace />} />
        </Routes>
      </main>
    </div>
  );
}

export default App;
