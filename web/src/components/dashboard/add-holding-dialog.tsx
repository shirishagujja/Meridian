"use client";

import { useState } from "react";

import { useAccounts } from "@/hooks/use-accounts";
import { useCreateHolding } from "@/hooks/use-investments";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

export function AddHoldingDialog() {
  const [open, setOpen] = useState(false);
  const [accountId, setAccountId] = useState("");
  const [symbol, setSymbol] = useState("");
  const [securityName, setSecurityName] = useState("");
  const [quantity, setQuantity] = useState("");
  const [costBasis, setCostBasis] = useState("");

  const { data: accounts } = useAccounts();
  const investmentAccounts = accounts?.filter((account) => account.type === "investment") ?? [];
  const createHolding = useCreateHolding();

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (!accountId) return;
    await createHolding.mutateAsync({
      account_id: accountId,
      symbol,
      security_name: securityName,
      quantity: parseFloat(quantity || "0"),
      cost_basis_minor: Math.round(parseFloat(costBasis || "0") * 100),
    });
    setSymbol("");
    setSecurityName("");
    setQuantity("");
    setCostBasis("");
    setOpen(false);
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger render={<Button size="sm">Add holding</Button>} />
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Add a holding</DialogTitle>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          {investmentAccounts.length === 0 ? (
            <p className="rounded-md bg-amber-50 p-3 text-sm text-amber-800">
              You don&rsquo;t have an account with type &ldquo;Investment&rdquo; yet, so there&rsquo;s
              nowhere to attach a holding. A money market or cash account doesn&rsquo;t count — close
              this, click <strong>Add account</strong>, and choose type <strong>Investment</strong>
              (e.g. &ldquo;Brokerage&rdquo;) first.
            </p>
          ) : (
            <>
              <div className="flex flex-col gap-2">
                <Label>Investment account</Label>
                <Select value={accountId} onValueChange={(value) => setAccountId(value ?? "")}>
                  <SelectTrigger>
                    <SelectValue placeholder="Choose an account">
                      {(value: string | null) => investmentAccounts.find((a) => a.id === value)?.name}
                    </SelectValue>
                  </SelectTrigger>
                  <SelectContent>
                    {investmentAccounts.map((account) => (
                      <SelectItem key={account.id} value={account.id}>
                        {account.name}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div className="flex flex-col gap-2">
                  <Label htmlFor="holding-symbol">Symbol</Label>
                  <Input
                    id="holding-symbol"
                    required
                    value={symbol}
                    onChange={(event) => setSymbol(event.target.value.toUpperCase())}
                    placeholder="VTI"
                  />
                </div>
                <div className="flex flex-col gap-2">
                  <Label htmlFor="holding-name">Name</Label>
                  <Input
                    id="holding-name"
                    required
                    value={securityName}
                    onChange={(event) => setSecurityName(event.target.value)}
                    placeholder="Vanguard Total Stock Market ETF"
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div className="flex flex-col gap-2">
                  <Label htmlFor="holding-quantity">Shares</Label>
                  <Input
                    id="holding-quantity"
                    type="number"
                    step="0.0001"
                    required
                    value={quantity}
                    onChange={(event) => setQuantity(event.target.value)}
                    placeholder="10"
                  />
                </div>
                <div className="flex flex-col gap-2">
                  <Label htmlFor="holding-cost">Total cost basis (USD)</Label>
                  <Input
                    id="holding-cost"
                    type="number"
                    step="0.01"
                    required
                    value={costBasis}
                    onChange={(event) => setCostBasis(event.target.value)}
                    placeholder="2500.00"
                  />
                </div>
              </div>
              <DialogFooter>
                <Button type="submit" disabled={!accountId || createHolding.isPending}>
                  {createHolding.isPending ? "Adding…" : "Add holding"}
                </Button>
              </DialogFooter>
            </>
          )}
        </form>
      </DialogContent>
    </Dialog>
  );
}
