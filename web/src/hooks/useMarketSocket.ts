import { useEffect, useRef, useState } from "react";
import { Quote } from "@/types/market";

export function useMarketSocket(symbols: string[]) {
  const [liveQuotes, setLiveQuotes] = useState<Record<string, Quote>>({});
  const [connected, setConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    if (typeof window === "undefined" || typeof WebSocket === "undefined") return;

    const configured = import.meta.env.VITE_WS_URL;
    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const wsUrl = configured || `${protocol}//${window.location.host}/api/v1/ws/market`;

    let closed = false;
    try {
      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        if (closed) return;
        setConnected(true);
        ws.send(JSON.stringify({ action: "subscribe", symbols }));
      };

      ws.onmessage = (evt) => {
        try {
          const msg = JSON.parse(evt.data);
          if (msg.type === "quote_batch" && Array.isArray(msg.quotes)) {
            setLiveQuotes((prev) => {
              const next = { ...prev };
              for (const q of msg.quotes) {
                next[q.ticker] = q;
              }
              return next;
            });
          }
        } catch {
          // ignore malformed frames
        }
      };

      ws.onclose = () => {
        if (!closed) setConnected(false);
      };
      ws.onerror = () => {
        if (!closed) setConnected(false);
      };
    } catch {
      setConnected(false);
    }

    return () => {
      closed = true;
      wsRef.current?.close();
    };
  }, [symbols.join(",")]);

  return { liveQuotes, connected };
}
