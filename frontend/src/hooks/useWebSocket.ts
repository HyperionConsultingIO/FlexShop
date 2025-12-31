/**
 * WebSocket hook for real-time simulation updates.
 */

import { useEffect, useRef, useCallback, useState } from 'react';
import type { WSMessage, WSCommand, SimulationSnapshot } from '../types';

interface UseWebSocketOptions {
  simulationId: string;
  onStateUpdate?: (data: SimulationSnapshot) => void;
  onEvent?: (event: Record<string, unknown>) => void;
  onStateChange?: (state: string) => void;
  onError?: (message: string) => void;
  autoReconnect?: boolean;
  reconnectInterval?: number;
}

interface UseWebSocketResult {
  isConnected: boolean;
  sendCommand: (command: WSCommand['command']) => void;
  disconnect: () => void;
}

export function useWebSocket({
  simulationId,
  onStateUpdate,
  onEvent,
  onStateChange,
  onError,
  autoReconnect = true,
  reconnectInterval = 3000,
}: UseWebSocketOptions): UseWebSocketResult {
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const [isConnected, setIsConnected] = useState(false);

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      return;
    }

    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/simulation/${simulationId}`;

    const ws = new WebSocket(wsUrl);

    ws.onopen = () => {
      setIsConnected(true);
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
        reconnectTimeoutRef.current = null;
      }
    };

    ws.onmessage = (event) => {
      try {
        const message: WSMessage = JSON.parse(event.data);

        switch (message.type) {
          case 'state_update':
            onStateUpdate?.(message.data as SimulationSnapshot);
            break;
          case 'event':
            onEvent?.(message.data as Record<string, unknown>);
            break;
          case 'state_change':
            onStateChange?.((message.data as { state: string }).state);
            break;
          case 'error':
            onError?.(message.message || 'Unknown error');
            break;
        }
      } catch (error) {
        console.error('Failed to parse WebSocket message:', error);
      }
    };

    ws.onclose = () => {
      setIsConnected(false);
      wsRef.current = null;

      if (autoReconnect) {
        reconnectTimeoutRef.current = setTimeout(() => {
          connect();
        }, reconnectInterval);
      }
    };

    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
      onError?.('WebSocket connection error');
    };

    wsRef.current = ws;
  }, [simulationId, onStateUpdate, onEvent, onStateChange, onError, autoReconnect, reconnectInterval]);

  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
      reconnectTimeoutRef.current = null;
    }
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setIsConnected(false);
  }, []);

  const sendCommand = useCallback((command: WSCommand['command']) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ command }));
    }
  }, []);

  useEffect(() => {
    connect();
    return () => {
      disconnect();
    };
  }, [connect, disconnect]);

  return {
    isConnected,
    sendCommand,
    disconnect,
  };
}
