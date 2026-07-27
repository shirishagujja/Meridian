"use client";

import { useState } from "react";

import { useCreateGoal } from "@/hooks/use-goals";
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

export function AddGoalDialog() {
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [target, setTarget] = useState("");
  const [current, setCurrent] = useState("");
  const [targetDate, setTargetDate] = useState("");
  const createGoal = useCreateGoal();

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    await createGoal.mutateAsync({
      name,
      target_amount_minor: Math.round(parseFloat(target || "0") * 100),
      current_amount_minor: Math.round(parseFloat(current || "0") * 100),
      target_date: targetDate || null,
    });
    setName("");
    setTarget("");
    setCurrent("");
    setTargetDate("");
    setOpen(false);
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger render={<Button size="sm">Add goal</Button>} />
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Add a savings goal</DialogTitle>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          <div className="flex flex-col gap-2">
            <Label htmlFor="goal-name">Name</Label>
            <Input
              id="goal-name"
              required
              value={name}
              onChange={(event) => setName(event.target.value)}
              placeholder="Emergency Fund"
            />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div className="flex flex-col gap-2">
              <Label htmlFor="goal-current">Saved so far (USD)</Label>
              <Input
                id="goal-current"
                type="number"
                step="0.01"
                value={current}
                onChange={(event) => setCurrent(event.target.value)}
                placeholder="0.00"
              />
            </div>
            <div className="flex flex-col gap-2">
              <Label htmlFor="goal-target">Target (USD)</Label>
              <Input
                id="goal-target"
                type="number"
                step="0.01"
                required
                value={target}
                onChange={(event) => setTarget(event.target.value)}
                placeholder="10000.00"
              />
            </div>
          </div>
          <div className="flex flex-col gap-2">
            <Label htmlFor="goal-date">Target date (optional)</Label>
            <Input
              id="goal-date"
              type="date"
              value={targetDate}
              onChange={(event) => setTargetDate(event.target.value)}
            />
          </div>
          <DialogFooter>
            <Button type="submit" disabled={createGoal.isPending}>
              {createGoal.isPending ? "Adding…" : "Add goal"}
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}
