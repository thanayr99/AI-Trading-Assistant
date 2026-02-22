import { getToken } from "./auth";

export function connectPriceSocket(symbol, onMessage) {
  const base = (import.meta.env.VITE_WS_URL || "ws://localhost:8000").replace(/\/$/, "");
  const token = getToken();
  const url = token
    ? `${base}/ws/prices/${symbol}?token=${encodeURIComponent(token)}`
    : `${base}/ws/prices/${symbol}`;
  const ws = new WebSocket(url);

  ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    onMessage(data);
  };

  return ws;
}
