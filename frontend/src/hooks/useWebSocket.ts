import { useEffect, useRef, useState } from 'react';
import { WS_BASE_URL } from '@/services/api';

interface UseWebSocketOptions<T> {
  path: string;
  enabled?: boolean;
  onMessage?: (data: T) => void;
}

export function useWebSocket<T = Record<string, unknown>>({
  path,
  enabled = true,
  onMessage,
}: UseWebSocketOptions<T>) {
  const [connected, setConnected] = useState(false);
  const [lastMessage, setLastMessage] = useState<T | null>(null);
  const onMessageRef = useRef(onMessage);
  onMessageRef.current = onMessage;

  useEffect(() => {
    if (!enabled) return;

    let socket: WebSocket | null = null;
    let reconnectTimer: number | null = null;
    let heartbeatTimer: number | null = null;
    let disposed = false;

    const connect = () => {
      if (disposed) return;
      const token = localStorage.getItem('cementiq_access_token');
      if (!token) {
        setConnected(false);
        return;
      }
      const connection = new WebSocket(`${WS_BASE_URL}${path}`);
      socket = connection;

      connection.onopen = () => {
        if (disposed) return;
        connection.send(JSON.stringify({ type: 'authenticate', token }));
        setConnected(true);
        heartbeatTimer = window.setInterval(() => {
          if (connection.readyState === WebSocket.OPEN) {
            connection.send('ping');
          }
        }, 25000);
      };

      connection.onmessage = (event) => {
        if (event.data === 'pong') return;
        try {
          const parsed = JSON.parse(event.data) as T;
          setLastMessage(parsed);
          onMessageRef.current?.(parsed);
        } catch {
          // Ignore non-JSON frames
        }
      };

      connection.onclose = () => {
        setConnected(false);
        if (heartbeatTimer) {
          clearInterval(heartbeatTimer);
          heartbeatTimer = null;
        }
        if (!disposed) {
          reconnectTimer = window.setTimeout(connect, 4000);
        }
      };

      connection.onerror = () => {
        connection.close();
      };
    };

    connect();

    return () => {
      disposed = true;
      if (reconnectTimer) clearTimeout(reconnectTimer);
      if (heartbeatTimer) clearInterval(heartbeatTimer);
      if (socket && socket.readyState <= WebSocket.OPEN) {
        socket.close();
      }
      setConnected(false);
    };
  }, [path, enabled]);

  return { connected, lastMessage };
}
