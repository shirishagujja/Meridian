"use client";

import { useDeleteGoal, useGoals } from "@/hooks/use-goals";
import { formatMinorUnits } from "@/lib/money";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";
import { AddGoalDialog } from "@/components/dashboard/add-goal-dialog";

export default function GoalsPage() {
  const { data: goals, isLoading } = useGoals();
  const deleteGoal = useDeleteGoal();

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-semibold">Savings goals</h1>
        <AddGoalDialog />
      </div>

      {isLoading && <p className="text-sm text-neutral-500">Loading…</p>}
      {!isLoading && goals?.length === 0 && (
        <p className="text-sm text-neutral-500">No goals yet. Add one to start tracking progress.</p>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {goals?.map((goal) => {
          const pct =
            goal.target_amount_minor > 0
              ? Math.min(100, (goal.current_amount_minor / goal.target_amount_minor) * 100)
              : 0;
          return (
            <Card key={goal.id}>
              <CardHeader className="flex-row items-center justify-between gap-2 space-y-0">
                <CardTitle className="text-base font-medium">{goal.name}</CardTitle>
                <Button
                  variant="ghost"
                  size="sm"
                  className="text-neutral-400 hover:text-red-600"
                  onClick={() => deleteGoal.mutate(goal.id)}
                >
                  Remove
                </Button>
              </CardHeader>
              <CardContent className="flex flex-col gap-2">
                <p className="text-2xl font-semibold tabular-nums">
                  {formatMinorUnits(goal.current_amount_minor)}
                  <span className="text-base font-normal text-neutral-500">
                    {" "}
                    / {formatMinorUnits(goal.target_amount_minor)}
                  </span>
                </p>
                <Progress value={pct} />
                {goal.target_date && (
                  <p className="text-xs text-neutral-500">Target: {goal.target_date}</p>
                )}
              </CardContent>
            </Card>
          );
        })}
      </div>
    </div>
  );
}
