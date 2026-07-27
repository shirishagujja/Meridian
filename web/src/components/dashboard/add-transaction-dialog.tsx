"use client";

import { useState } from "react";

import { useAccounts } from "@/hooks/use-accounts";
import { useCategories } from "@/hooks/use-categories";
import { useCreateTransaction } from "@/hooks/use-transactions";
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

type TransactionKind = "expense" | "income";

function todayIsoDate(): string {
  return new Date().toISOString().slice(0, 10);
}

export function AddTransactionDialog() {
  const [open, setOpen] = useState(false);
  const [accountId, setAccountId] = useState<string>("");
  const [categoryId, setCategoryId] = useState<string>("");
  const [merchant, setMerchant] = useState("");
  const [amount, setAmount] = useState("");
  const [kind, setKind] = useState<TransactionKind>("expense");
  const [txnDate, setTxnDate] = useState(todayIsoDate());

  const { data: accounts } = useAccounts();
  const { data: categories } = useCategories();
  const createTransaction = useCreateTransaction();

  const canSubmit = accountId && merchant && amount;

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (!accountId) return;

    const magnitude = Math.round(parseFloat(amount || "0") * 100);
    await createTransaction.mutateAsync({
      account_id: accountId,
      category_id: categoryId || null,
      merchant_name: merchant,
      amount_minor: kind === "expense" ? -magnitude : magnitude,
      txn_date: txnDate,
    });

    setMerchant("");
    setAmount("");
    setCategoryId("");
    setOpen(false);
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger render={<Button size="sm">Add transaction</Button>} />
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Add a transaction</DialogTitle>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <div className="flex flex-col gap-2">
            <Label>Account</Label>
            <Select value={accountId} onValueChange={(value) => setAccountId(value ?? "")}>
              <SelectTrigger>
                <SelectValue placeholder="Choose an account">
                  {(value: string | null) => accounts?.find((account) => account.id === value)?.name}
                </SelectValue>
              </SelectTrigger>
              <SelectContent>
                {accounts?.map((account) => (
                  <SelectItem key={account.id} value={account.id}>
                    {account.name}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          <div className="flex flex-col gap-2">
            <Label htmlFor="txn-merchant">Merchant</Label>
            <Input
              id="txn-merchant"
              required
              value={merchant}
              onChange={(event) => setMerchant(event.target.value)}
              placeholder="Blue Bottle Coffee"
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="flex flex-col gap-2">
              <Label>Type</Label>
              <Select value={kind} onValueChange={(value) => setKind(value as TransactionKind)}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="expense">Expense</SelectItem>
                  <SelectItem value="income">Income</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="flex flex-col gap-2">
              <Label htmlFor="txn-amount">Amount (USD)</Label>
              <Input
                id="txn-amount"
                type="number"
                step="0.01"
                min="0"
                required
                value={amount}
                onChange={(event) => setAmount(event.target.value)}
                placeholder="0.00"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="flex flex-col gap-2">
              <Label>Category</Label>
              <Select value={categoryId} onValueChange={(value) => setCategoryId(value ?? "")}>
                <SelectTrigger>
                  <SelectValue placeholder="Uncategorized">
                    {(value: string | null) => categories?.find((category) => category.id === value)?.name}
                  </SelectValue>
                </SelectTrigger>
                <SelectContent>
                  {categories?.map((category) => (
                    <SelectItem key={category.id} value={category.id}>
                      {category.name}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="flex flex-col gap-2">
              <Label htmlFor="txn-date">Date</Label>
              <Input
                id="txn-date"
                type="date"
                required
                value={txnDate}
                onChange={(event) => setTxnDate(event.target.value)}
              />
            </div>
          </div>

          <DialogFooter>
            <Button type="submit" disabled={!canSubmit || createTransaction.isPending}>
              {createTransaction.isPending ? "Adding…" : "Add transaction"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
