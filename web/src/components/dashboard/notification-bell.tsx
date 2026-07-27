"use client";

import { useState } from "react";

import { useAlerts, useMarkAlertRead } from "@/hooks/use-alerts";
import { useLiveNotifications } from "@/hooks/use-live-notifications";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";

const SEVERITY_VARIANT: Record<string, "default" | "secondary" | "destructive"> = {
  info: "secondary",
  warning: "default",
  critical: "destructive",
};

export function NotificationBell() {
  const [toast, setToast] = useState<string | null>(null);
  const { data: alerts } = useAlerts();
  const markRead = useMarkAlertRead();

  useLiveNotifications((notification) => {
    if (notification.type === "alert") {
      const title = (notification.data as { title?: string }).title ?? "New alert";
      setToast(title);
      setTimeout(() => setToast(null), 6000);
    }
  });

  const unreadCount = alerts?.filter((alert) => !alert.read_at).length ?? 0;

  return (
    <div className="relative">
      <Popover>
        <PopoverTrigger
          render={
            <Button variant="outline" size="sm" className="relative">
              Alerts
              {unreadCount > 0 && (
                <span className="absolute -top-1.5 -right-1.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-red-600 px-1 text-[10px] font-medium text-white">
                  {unreadCount}
                </span>
              )}
            </Button>
          }
        />
        <PopoverContent align="end" className="w-80 p-0">
          <div className="max-h-96 overflow-y-auto">
            {!alerts?.length && (
              <p className="p-4 text-sm text-neutral-500">No alerts yet.</p>
            )}
            {alerts?.map((alert) => (
              <div
                key={alert.id}
                className={`flex flex-col gap-1 border-b border-neutral-100 p-3 last:border-0 ${
                  alert.read_at ? "opacity-60" : ""
                }`}
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-medium">{alert.title}</span>
                  <Badge variant={SEVERITY_VARIANT[alert.severity] ?? "secondary"}>{alert.severity}</Badge>
                </div>
                <p className="text-xs text-neutral-600">{alert.detail}</p>
                {!alert.read_at && (
                  <button
                    className="self-start text-xs font-medium text-neutral-500 underline hover:text-neutral-900"
                    onClick={() => markRead.mutate(alert.id)}
                  >
                    Mark read
                  </button>
                )}
              </div>
            ))}
          </div>
        </PopoverContent>
      </Popover>

      {toast && (
        <div className="absolute top-full right-0 z-50 mt-2 w-72 rounded-lg border border-neutral-200 bg-white p-3 text-sm shadow-lg">
          {toast}
        </div>
      )}
    </div>
  );
}
