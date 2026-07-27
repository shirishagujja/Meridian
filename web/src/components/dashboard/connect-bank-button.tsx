"use client";

import { useEffect, useState } from "react";
import { usePlaidLink } from "react-plaid-link";

import { useCreateLinkToken, useLinkInstitution } from "@/hooks/use-institutions";
import { Button } from "@/components/ui/button";

export function ConnectBankButton() {
  const [linkToken, setLinkToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const createLinkToken = useCreateLinkToken();
  const linkInstitution = useLinkInstitution();

  const { open, ready } = usePlaidLink({
    token: linkToken ?? "",
    onSuccess: (publicToken, metadata) => {
      if (!publicToken) return;
      void linkInstitution.mutateAsync({
        public_token: publicToken,
        institution_name: metadata.institution?.name ?? "Bank",
      });
    },
  });

  useEffect(() => {
    if (linkToken && ready) {
      open();
    }
  }, [linkToken, ready, open]);

  async function handleClick() {
    setError(null);
    try {
      const token = await createLinkToken.mutateAsync();
      setLinkToken(token);
    } catch (err) {
      const status = (err as { response?: { status?: number } }).response?.status;
      setError(
        status === 503
          ? "Plaid isn't configured — add PLAID_CLIENT_ID / PLAID_SECRET to apps/core-api/.env (free sandbox keys at dashboard.plaid.com/signup)."
          : "Couldn't start bank linking."
      );
    }
  }

  return (
    <div className="flex flex-col items-end gap-1.5">
      <Button size="sm" variant="outline" onClick={handleClick} disabled={createLinkToken.isPending}>
        Connect a bank
      </Button>
      {error && <p className="max-w-64 text-right text-xs text-red-600">{error}</p>}
    </div>
  );
}
