"use client";

import { useState } from "react";

import { useBudgetActual, useUpsertBudget } from "@/hooks/use-budgets";
import { useCategories } from "@/hooks/use-categories";
import { formatMinorUnits } from "@/lib/money";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Progress } from "@/components/ui/progress";

function currentMonthIso(): string {
  const now = new Date();
  return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-01`;
}

export default function BudgetsPage() {
  const [month] = useState(currentMonthIso());
  const { data: actuals, isLoading } = useBudgetActual(month);
  const { data: categories } = useCategories();
  const upsertBudget = useUpsertBudget();
  const [drafts, setDrafts] = useState<Record<string, string>>({});

  const monthLabel = new Date(`${month}T00:00:00`).toLocaleDateString("en-US", {
    month: "long",
    year: "numeric",
  });

  const rows = (categories ?? []).map((category) => {
    const actual = actuals?.find((a) => a.category_id === category.id);
    return {
      categoryId: category.id,
      categoryName: category.name,
      budgetedMinor: actual?.budgeted_minor ?? 0,
      actualMinor: actual?.actual_minor ?? 0,
    };
  });

  async function handleSetBudget(categoryId: string) {
    const raw = drafts[categoryId];
    if (!raw) return;
    await upsertBudget.mutateAsync({
      category_id: categoryId,
      month,
      amount_minor: Math.round(parseFloat(raw) * 100),
    });
    setDrafts((prev) => ({ ...prev, [categoryId]: "" }));
  }

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-xl font-semibold">Budgets</h1>
        <p className="text-sm text-neutral-500">{monthLabel}</p>
      </div>

      {isLoading && <p className="text-sm text-neutral-500">Loading…</p>}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        {rows.map((row) => {
          const pct = row.budgetedMinor > 0 ? Math.min(100, (row.actualMinor / row.budgetedMinor) * 100) : 0;
          const overBudget = row.budgetedMinor > 0 && row.actualMinor > row.budgetedMinor;
          return (
            <Card key={row.categoryId}>
              <CardHeader>
                <CardTitle className="text-base font-medium">{row.categoryName}</CardTitle>
              </CardHeader>
              <CardContent className="flex flex-col gap-3">
                <div className="flex items-baseline justify-between text-sm">
                  <span className={overBudget ? "font-medium text-red-600" : "text-neutral-700"}>
                    {formatMinorUnits(row.actualMinor)} spent
                  </span>
                  <span className="text-neutral-500">
                    of {row.budgetedMinor > 0 ? formatMinorUnits(row.budgetedMinor) : "no budget set"}
                  </span>
                </div>
                {row.budgetedMinor > 0 && (
                  <Progress value={pct} className={overBudget ? "[&>div]:bg-red-600" : undefined} />
                )}
                <div className="flex gap-2">
                  <Input
                    type="number"
                    step="0.01"
                    placeholder="Set monthly budget"
                    value={drafts[row.categoryId] ?? ""}
                    onChange={(event) =>
                      setDrafts((prev) => ({ ...prev, [row.categoryId]: event.target.value }))
                    }
                  />
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => handleSetBudget(row.categoryId)}
                    disabled={!drafts[row.categoryId] || upsertBudget.isPending}
                  >
                    Save
                  </Button>
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
