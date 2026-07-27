"use client";

import { useNetWorthHistory, useRecomputeNetWorth } from "@/hooks/use-networth";
import { formatMinorUnits } from "@/lib/money";
import { Button } from "@/components/ui/button";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { NetWorthChart } from "@/components/dashboard/net-worth-chart";

export default function NetWorthPage() {
  const { data: snapshots, isLoading } = useNetWorthHistory();
  const recompute = useRecomputeNetWorth();

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold">Net worth</h1>
          <p className="text-sm text-neutral-500">
            Snapshotted daily — this page reads yesterday&rsquo;s rollup, not a live recomputation.
          </p>
        </div>
        <Button size="sm" variant="outline" onClick={() => recompute.mutate()} disabled={recompute.isPending}>
          {recompute.isPending ? "Recomputing…" : "Recompute now"}
        </Button>
      </div>

      {isLoading && <p className="text-sm text-neutral-500">Loading…</p>}

      {!isLoading && snapshots && <NetWorthChart snapshots={snapshots} />}

      {!!snapshots?.length && (
        <div className="rounded-lg border border-neutral-200 bg-white">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Date</TableHead>
                <TableHead className="text-right">Assets</TableHead>
                <TableHead className="text-right">Liabilities</TableHead>
                <TableHead className="text-right">Net worth</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {[...snapshots].reverse().map((snapshot) => (
                <TableRow key={snapshot.id}>
                  <TableCell className="text-neutral-600">{snapshot.snapshot_date}</TableCell>
                  <TableCell className="text-right tabular-nums">
                    {formatMinorUnits(snapshot.assets_minor)}
                  </TableCell>
                  <TableCell className="text-right tabular-nums">
                    {formatMinorUnits(snapshot.liabilities_minor)}
                  </TableCell>
                  <TableCell className="text-right font-medium tabular-nums">
                    {formatMinorUnits(snapshot.net_worth_minor)}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
    </div>
  );
}
