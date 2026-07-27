"use client";

import { useAccounts } from "@/hooks/use-accounts";
import { useCategories } from "@/hooks/use-categories";
import { useTransactions } from "@/hooks/use-transactions";
import { formatMinorUnits } from "@/lib/money";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { AddTransactionDialog } from "@/components/dashboard/add-transaction-dialog";

export function TransactionsSection() {
  const { data: transactions, isLoading } = useTransactions();
  const { data: accounts } = useAccounts();
  const { data: categories } = useCategories();

  const accountNameById = new Map(accounts?.map((account) => [account.id, account.name]));
  const categoryNameById = new Map(categories?.map((category) => [category.id, category.name]));

  return (
    <section className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold">Transactions</h2>
        <AddTransactionDialog />
      </div>

      {isLoading && <p className="text-sm text-neutral-500">Loading transactions…</p>}

      {!isLoading && transactions?.length === 0 && (
        <p className="text-sm text-neutral-500">No transactions yet.</p>
      )}

      {!!transactions?.length && (
        <div className="rounded-lg border border-neutral-200 bg-white">
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Date</TableHead>
                <TableHead>Merchant</TableHead>
                <TableHead>Account</TableHead>
                <TableHead>Category</TableHead>
                <TableHead className="text-right">Amount</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {transactions.map((transaction) => (
                <TableRow key={transaction.id}>
                  <TableCell className="whitespace-nowrap text-neutral-600">
                    {transaction.txn_date}
                  </TableCell>
                  <TableCell className="font-medium">{transaction.merchant_name}</TableCell>
                  <TableCell className="text-neutral-600">
                    {accountNameById.get(transaction.account_id) ?? "—"}
                  </TableCell>
                  <TableCell className="text-neutral-600">
                    {transaction.category_id
                      ? categoryNameById.get(transaction.category_id) ?? "—"
                      : "Uncategorized"}
                  </TableCell>
                  <TableCell
                    className={`text-right tabular-nums ${
                      transaction.amount_minor < 0 ? "text-neutral-900" : "text-emerald-600"
                    }`}
                  >
                    {formatMinorUnits(transaction.amount_minor, transaction.currency)}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      )}
    </section>
  );
}
