"use client";

import { useGenerateInsight, useLatestInsight } from "@/hooks/use-insights";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function InsightCard() {
  const { data: insight, isLoading } = useLatestInsight();
  const generateInsight = useGenerateInsight();

  if (isLoading) return null;

  return (
    <Card className="border-neutral-200 bg-gradient-to-br from-emerald-50 to-white">
      <CardHeader className="flex-row items-center justify-between space-y-0">
        <CardTitle className="text-base font-medium">This month, in plain English</CardTitle>
        <Button
          size="sm"
          variant="outline"
          onClick={() => generateInsight.mutate()}
          disabled={generateInsight.isPending}
        >
          {generateInsight.isPending ? "Generating…" : insight ? "Refresh" : "Generate"}
        </Button>
      </CardHeader>
      <CardContent>
        {insight ? (
          <p className="text-sm text-neutral-700">{insight.summary}</p>
        ) : (
          <p className="text-sm text-neutral-500">
            No summary yet this period — generate one from your categorized spending so far.
          </p>
        )}
      </CardContent>
    </Card>
  );
}
