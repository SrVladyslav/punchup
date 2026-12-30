import { useCallback, useEffect, useReducer, useRef, useState } from "react";
import { emptyState, reduce } from "./scriptState";

/** Live connection to one script. Every (re)connect starts from a server snapshot. */
export function useScriptSocket(scriptId: number | null) {
  const [state, dispatch] = useReducer(reduce, emptyState);
  const [connected, setConnected] = useState(false);
  const socketRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    dispatch(null);
    if (scriptId === null) return;
    let closed = false;
    let retry: number | undefined;
    let delay = 500;

    const connect = () => {
      const protocol = location.protocol === "https:" ? "wss" : "ws";
      const socket = new WebSocket(`${protocol}://${location.host}/ws/scripts/${scriptId}`);
      socketRef.current = socket;
      socket.onopen = () => {
        delay = 500;
        setConnected(true);
      };
      socket.onmessage = (event) => {
        if (!closed) dispatch(JSON.parse(event.data));
      };
      socket.onclose = () => {
        if (closed) return;
        setConnected(false);
        retry = window.setTimeout(connect, delay);
        delay = Math.min(delay * 2, 5000);
      };
    };
    connect();

    return () => {
      closed = true;
      window.clearTimeout(retry);
      socketRef.current?.close();
      socketRef.current = null;
      setConnected(false);
    };
  }, [scriptId]);

  const send = useCallback((data: object) => {
    const socket = socketRef.current;
    if (socket?.readyState !== WebSocket.OPEN) return false;
    socket.send(JSON.stringify(data));
    return true;
  }, []);

  return {
    state,
    connected,
    sendMessage: (content: string) => send({ type: "message", content }),
    cancel: () => send({ type: "cancel" }),
  };
}
