import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiClient } from "@/lib/api-client";

export interface Insight {
  id: string;
  period_start: string;
  period_end: string;
  summary: string;
  created_at: string;
}

export function useLatestInsight() {
  return useQuery({
    queryKey: ["insights", "latest"],
    queryFn: async () => {
      try {
        return (await apiClient.get<Insight>("/api/v1/insights/latest")).data;
      } catch (err) {
        const status = (err as { response?: { status?: number } }).response?.status;
        if (status === 404) return null;
        throw err;
      }
    },
  });
}

export function useGenerateInsight() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: async () => (await apiClient.post<Insight>("/api/v1/insights/generate")).data,
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["insights"] });
    },
  });
}
