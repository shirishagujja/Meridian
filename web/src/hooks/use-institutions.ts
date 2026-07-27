import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiClient } from "@/lib/api-client";
import type { Institution } from "@/lib/types";

export function useInstitutions() {
  return useQuery({
    queryKey: ["institutions"],
    queryFn: async () => (await apiClient.get<Institution[]>("/api/v1/institutions")).data,
  });
}

export function useCreateLinkToken() {
  return useMutation({
    mutationFn: async () =>
      (await apiClient.post<{ link_token: string }>("/api/v1/institutions/link-token")).data.link_token,
  });
}

export function useLinkInstitution() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (input: { public_token: string; institution_name: string }) =>
      (await apiClient.post<Institution>("/api/v1/institutions", input)).data,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["institutions"] });
      void queryClient.invalidateQueries({ queryKey: ["accounts"] });
      void queryClient.invalidateQueries({ queryKey: ["transactions"] });
    },
  });
}

export function useSyncInstitution() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async (institutionId: string) =>
      (await apiClient.post<{ transactions_changed: number }>(`/api/v1/institutions/${institutionId}/sync`)).data,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["accounts"] });
      void queryClient.invalidateQueries({ queryKey: ["transactions"] });
    },
  });
}
