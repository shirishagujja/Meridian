import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef } from "react";

import { useAuthStore } from "@/lib/auth-store";
import { resolveApiUrl } from "@/lib/resolve-api-url";

interface LiveNotification {
  type: "alert" | "insight";
  data: Record<string, unknown>;
}

export function useLiveNotifications(onNotification?: (notification: LiveNotification) => void) {
  const accessToken = useAuthStore((state) => state.accessToken);
  const queryClient = useQueryClient();
  const socketRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    if (!accessToken) return;

    const wsUrl = `${resolveApiUrl().replace(/^http/, "ws")}/ws/live?token=${encodeURIComponent(accessToken)}`;
    const socket = new WebSocket(wsUrl);
    socketRef.current = socket;

    socket.onmessage = (event) => {
      try {
        const notification = JSON.parse(event.data) as LiveNotification;
        if (notification.type === "alert") {
          void queryClient.invalidateQueries({ queryKey: ["alerts"] });
        }
        onNotification?.(notification);
      } catch {
        // Ignore malformed frames rather than crashing the socket handler.
      }
    };

    return () => {
      socket.close();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [accessToken]);
}
