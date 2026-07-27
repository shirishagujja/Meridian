"use client";

import { useAccounts } from "@/hooks/use-accounts";
import { useInstitutions, useSyncInstitution } from "@/hooks/use-institutions";
import { formatMinorUnits } from "@/lib/money";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { AddAccountDialog } from "@/components/dashboard/add-account-dialog";
import { ConnectBankButton } from "@/components/dashboard/connect-bank-button";

export function AccountsSection() {
  const { data: accounts, isLoading } = useAccounts();
  const { data: institutions } = useInstitutions();
  const syncInstitution = useSyncInstitution();

  return (
    <section className="flex flex-col gap-4">
      <div className="flex items-center justify-between">
        <h2 className="text-lg font-semibold">Accounts</h2>
        <div className="flex items-center gap-2">
          <AddAccountDialog />
          <ConnectBankButton />
        </div>
      </div>

      {!!institutions?.length && (
        <div className="flex flex-wrap gap-2">
          {institutions.map((institution) => (
            <div
              key={institution.id}
              className="flex items-center gap-2 rounded-full border border-neutral-200 bg-white py-1 pr-1 pl-3 text-xs"
            >
              <span className="font-medium">{institution.name}</span>
              <Badge variant={institution.status === "active" ? "secondary" : "destructive"}>
                {institution.status}
              </Badge>
              <Button
                size="sm"
                variant="ghost"
                className="h-6 px-2 text-xs"
                onClick={() => syncInstitution.mutate(institution.id)}
                disabled={syncInstitution.isPending}
              >
                Sync
              </Button>
            </div>
          ))}
        </div>
      )}

      {isLoading && <p className="text-sm text-neutral-500">Loading accounts…</p>}

      {!isLoading && accounts?.length === 0 && (
        <p className="text-sm text-neutral-500">No accounts yet. Add one manually or connect a bank.</p>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {accounts?.map((account) => (
          <Card key={account.id}>
            <CardHeader className="flex-row items-center justify-between gap-2 space-y-0">
              <CardTitle className="text-base font-medium">{account.name}</CardTitle>
              <Badge variant="secondary" className="capitalize">
                {account.type}
              </Badge>
            </CardHeader>
            <CardContent>
              <p className="text-2xl font-semibold tabular-nums">
                {formatMinorUnits(account.current_balance_minor, account.currency)}
              </p>
            </CardContent>
          </Card>
        ))}
      </div>
    </section>
  );
}
