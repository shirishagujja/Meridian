"use client";

import type { NetWorthSnapshot } from "@/lib/types";
import { formatMinorUnits } from "@/lib/money";

const WIDTH = 640;
const HEIGHT = 160;
const PADDING = 8;

export function NetWorthChart({ snapshots }: { snapshots: NetWorthSnapshot[] }) {
  if (snapshots.length < 2) {
    return (
      <div className="flex h-40 items-center justify-center rounded-lg border border-neutral-200 bg-white text-sm text-neutral-500">
        Not enough history yet — recompute on a few different days to see a trend.
      </div>
    );
  }

  const values = snapshots.map((s) => s.net_worth_minor);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const range = max - min || 1;

  const points = snapshots.map((snapshot, index) => {
    const x = PADDING + (index / (snapshots.length - 1)) * (WIDTH - PADDING * 2);
    const y = HEIGHT - PADDING - ((snapshot.net_worth_minor - min) / range) * (HEIGHT - PADDING * 2);
    return { x, y, snapshot };
  });

  const linePath = points.map((p, i) => `${i === 0 ? "M" : "L"}${p.x},${p.y}`).join(" ");
  const areaPath = `${linePath} L${points[points.length - 1].x},${HEIGHT} L${points[0].x},${HEIGHT} Z`;
  const last = points[points.length - 1];

  return (
    <div className="rounded-lg border border-neutral-200 bg-white p-4">
      <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} className="w-full" role="img" aria-label="Net worth over time">
        <line x1={PADDING} y1={HEIGHT - PADDING} x2={WIDTH - PADDING} y2={HEIGHT - PADDING} stroke="#E5E5E5" />
        <path d={areaPath} fill="#DCE7E1" opacity={0.6} />
        <path d={linePath} fill="none" stroke="#1F473D" strokeWidth={2} />
        <circle cx={last.x} cy={last.y} r={3.5} fill="#1F473D" />
      </svg>
      <p className="mt-2 text-sm text-neutral-600">
        Latest: <span className="font-medium tabular-nums text-neutral-900">{formatMinorUnits(last.snapshot.net_worth_minor)}</span>{" "}
        as of {last.snapshot.snapshot_date}
      </p>
    </div>
  );
}
