"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { WS_URL } from "@/lib/api";
import type { StreamEvent } from "@/types";

type UseWebSocketOptions = {
  sessionId: string;
  onEvent: (event: StreamEvent) => void;
};

export function useWebSocket({ sessionId, onEvent }: UseWebSocketOptions) {
  const socketRef = useRef<WebSocket | null>(null);
  const [connected, setConnected] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => () => {
    const old = socketRef.current;
    socketRef.current = null;
    old?.close();
  }, [sessionId]);

  const connect = useCallback(() => {
    if (socketRef.current?.readyState === WebSocket.OPEN) return socketRef.current;

    const socket = new WebSocket(`${WS_URL}/api/v1/chat/ws/${sessionId}`);
    socketRef.current = socket;

    socket.onopen = () => {
      setConnected(true);
      setError("");
    };
    socket.onclose = (event) => {
      if (socketRef.current !== socket) return;
      socketRef.current = null;
      setConnected(false);
      setError("offline");
      if (event.code === 1008) window.dispatchEvent(new Event("domus-verify"));
    };
    socket.onerror = () => {
      setConnected(false);
      setError("offline");
    };
    socket.onmessage = (event) => {
      if (socketRef.current !== socket) return;
      try { onEvent(JSON.parse(event.data) as StreamEvent); }
      catch { socket.close(); }
    };

    return socket;
  }, [onEvent, sessionId]);

  const send = useCallback(
    (message: string) => {
      setError("");
      const socket = connect();
      const payload = JSON.stringify({ message, timezone: Intl.DateTimeFormat().resolvedOptions().timeZone });
      if (socket.readyState === WebSocket.OPEN) {
        socket.send(payload);
        return;
      }
      socket.onopen = () => {
        if (socketRef.current !== socket) return;
        setConnected(true);
        setError("");
        socket.send(payload);
      };
    },
    [connect],
  );

  return { connected, error, send };
}
