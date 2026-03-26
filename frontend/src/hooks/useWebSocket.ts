import { useEffect, useRef, useCallback } from "react";
import type { WSMessage } from "../types";

export function useWebSocket(
  duelId: string | null,
  onMessage: (msg: WSMessage) => void
): { connected: boolean } {
  const connectedRef = useRef(false);
  const onMessageRef = useRef(onMessage);
  const wsRef = useRef<WebSocket | null>(null);
  const attemptRef = useRef(0);
  const mountedRef = useRef(true);

  useEffect(() => {
    onMessageRef.current = onMessage;
  }, [onMessage]);

  const connect = useCallback((id: string) => {
    if (!mountedRef.current) return;

    const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
    const ws = new WebSocket(`${protocol}//${window.location.host}/ws/duel/${id}`);
    wsRef.current = ws;

    ws.onopen = () => {
      if (!mountedRef.current) return;
      connectedRef.current = true;
      attemptRef.current = 0;
    };

    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data) as WSMessage;
        onMessageRef.current(msg);
      } catch {
        // ignore malformed messages
      }
    };

    ws.onclose = () => {
      if (!mountedRef.current) return;
      connectedRef.current = false;
      wsRef.current = null;

      const delay = Math.min(1000 * Math.pow(2, attemptRef.current), 30000);
      attemptRef.current += 1;
      setTimeout(() => {
        if (mountedRef.current) connect(id);
      }, delay);
    };

    ws.onerror = () => {
      ws.close();
    };
  }, []);

  useEffect(() => {
    mountedRef.current = true;
    attemptRef.current = 0;

    if (duelId) {
      connect(duelId);
    }

    return () => {
      mountedRef.current = false;
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
    };
  }, [duelId, connect]);

  return { connected: connectedRef.current };
}
