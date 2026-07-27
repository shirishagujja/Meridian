"use client";

import { useState } from "react";

import {
  useAddToWatchlist,
  useHoldings,
  useRemoveFromWatchlist,
  useWatchlist,
} from "@/hooks/use-investments";
import { formatMinorUnits } from "@/lib/money";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { AddHoldingDialog } from "@/components/dashboard/add-holding-dialog";

function priceCell(priceMinor: number | null): string {
  return priceMinor === null ? "No price yet" : formatMinorUnits(priceMinor);
}

export default function InvestmentsPage() {
  const { data: holdings, isLoading: holdingsLoading } = useHoldings();
  const { data: watchlist, isLoading: watchlistLoading } = useWatchlist();
  const addToWatchlist = useAddToWatchlist();
  const removeFromWatchlist = useRemoveFromWatchlist();
  const [watchSymbol, setWatchSymbol] = useState("");
  const [watchName, setWatchName] = useState("");

  async function handleAddWatch(event: React.FormEvent) {
    event.preventDefault();
    if (!watchSymbol || !watchName) return;
    await addToWatchlist.mutateAsync({ symbol: watchSymbol.toUpperCase(), security_name: watchName });
    setWatchSymbol("");
    setWatchName("");
  }

  return (
    <div className="flex flex-col gap-10">
      <section className="flex flex-col gap-4">
        <div className="flex items-center justify-between">
          <h1 className="text-xl font-semibold">Holdings</h1>
          <AddHoldingDialog />
        </div>

        {holdingsLoading && <p className="text-sm text-neutral-500">Loading…</p>}
        {!holdingsLoading && holdings?.length === 0 && (
          <p className="text-sm text-neutral-500">
            No holdings yet. Prices populate once the market-data service is configured.
          </p>
        )}

        {!!holdings?.length && (
          <div className="rounded-lg border border-neutral-200 bg-white">
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Symbol</TableHead>
                  <TableHead>Name</TableHead>
                  <TableHead className="text-right">Shares</TableHead>
                  <TableHead className="text-right">Cost basis</TableHead>
                  <TableHead className="text-right">Price</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {holdings.map((holding) => (
                  <TableRow key={holding.id}>
                    <TableCell className="font-medium">{holding.security.symbol}</TableCell>
                    <TableCell className="text-neutral-600">{holding.security.name}</TableCell>
                    <TableCell className="text-right tabular-nums">{holding.quantity}</TableCell>
                    <TableCell className="text-right tabular-nums">
                      {formatMinorUnits(holding.cost_basis_minor)}
                    </TableCell>
                    <TableCell className="text-right tabular-nums text-neutral-600">
                      {priceCell(holding.security.latest_price_minor)}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        )}
      </section>

      <section className="flex flex-col gap-4">
        <h2 className="text-lg font-semibold">Watchlist</h2>
        <form onSubmit={handleAddWatch} className="flex gap-2">
          <Input
            placeholder="Symbol (e.g. AAPL)"
            value={watchSymbol}
            onChange={(event) => setWatchSymbol(event.target.value)}
            className="max-w-40"
          />
          <Input
            placeholder="Name (e.g. Apple Inc.)"
            value={watchName}
            onChange={(event) => setWatchName(event.target.value)}
          />
          <Button type="submit" variant="outline" disabled={addToWatchlist.isPending}>
            Add
          </Button>
        </form>

        {watchlistLoading && <p className="text-sm text-neutral-500">Loading…</p>}
        {!watchlistLoading && watchlist?.length === 0 && (
          <p className="text-sm text-neutral-500">Your watchlist is empty.</p>
        )}

        <div className="flex flex-col gap-2">
          {watchlist?.map((item) => (
            <div
              key={item.id}
              className="flex items-center justify-between rounded-lg border border-neutral-200 bg-white px-4 py-2.5"
            >
              <div>
                <span className="font-medium">{item.security.symbol}</span>{" "}
                <span className="text-sm text-neutral-500">{item.security.name}</span>
              </div>
              <div className="flex items-center gap-3">
                <span className="text-sm tabular-nums text-neutral-600">
                  {priceCell(item.security.latest_price_minor)}
                </span>
                <Button
                  variant="ghost"
                  size="sm"
                  className="text-neutral-400 hover:text-red-600"
                  onClick={() => removeFromWatchlist.mutate(item.id)}
                >
                  Remove
                </Button>
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
