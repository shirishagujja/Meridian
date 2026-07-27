import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiClient } from "@/lib/api-client";
import type { Goal } from "@/lib/types";

export function useGoals() {
  return useQuery({
    queryKey: ["goals"],
    queryFn: async () => (await apiClient.get<Goal[]>("/api/v1/goals")).data,
  });
}

export interface CreateGoalInput {
  name: string;
  target_amount_minor: number;
  current_amount_minor: number;
  target_date: string | null;
}

export function useCreateGoal() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (input: CreateGoalInput) => (await apiClient.post<Goal>("/api/v1/goals", input)).data,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["goals"] });
    },
  });
}

export function useDeleteGoal() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (goalId: string) => {
      await apiClient.delete(`/api/v1/goals/${goalId}`);
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["goals"] });
    },
  });
}
