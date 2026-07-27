import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiClient } from "@/lib/api-client";
import type { Holding, WatchlistItem } from "@/lib/types";

export function useHoldings() {
  return useQuery({
    queryKey: ["holdings"],
    queryFn: async () => (await apiClient.get<Holding[]>("/api/v1/investments/holdings")).data,
  });
}

export interface CreateHoldingInput {
  account_id: string;
  symbol: string;
  security_name: string;
  quantity: number;
  cost_basis_minor: number;
}

export function useCreateHolding() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (input: CreateHoldingInput) =>
      (await apiClient.post<Holding>("/api/v1/investments/holdings", input)).data,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["holdings"] });
    },
  });
}

export function useWatchlist() {
  return useQuery({
    queryKey: ["watchlist"],
    queryFn: async () => (await apiClient.get<WatchlistItem[]>("/api/v1/investments/watchlist")).data,
  });
}

export function useAddToWatchlist() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (input: { symbol: string; security_name: string }) =>
      (await apiClient.post<WatchlistItem>("/api/v1/investments/watchlist", input)).data,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["watchlist"] });
    },
  });
}

export function useRemoveFromWatchlist() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (itemId: string) => {
      await apiClient.delete(`/api/v1/investments/watchlist/${itemId}`);
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["watchlist"] });
    },
  });
}
