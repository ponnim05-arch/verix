import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api } from "./api";

export const useOverview = () => useQuery({ queryKey: ["overview"], queryFn: api.overview });
const POLL_MS = 2000;
/** While any document is still processing the list refreshes itself, so "Processing" never goes stale. */
export const useDocuments = (p: { status?: string; category?: string; q?: string } = {}) =>
  useQuery({ queryKey: ["documents", p], queryFn: () => api.documents(p), refetchInterval: (q) => (q.state.data?.some((d) => d.processing) ? POLL_MS : false) });
export const useResult = (id: string) => useQuery({ queryKey: ["result", id], queryFn: () => api.result(id) });
export const useRecovery = (id: string) => useQuery({ queryKey: ["recovery", id], queryFn: () => api.recovery(id) });
export const useReview = () => useQuery({ queryKey: ["review"], queryFn: api.review });
export const useReports = () => useQuery({ queryKey: ["reports"], queryFn: api.reports });

/** Deleting changes the library, the overview numbers, the review queue and the reports, so everything is refetched. */
export function useDeleteDocument() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: (id: string) => api.deleteDocument(id), onSuccess: () => qc.invalidateQueries() });
}
export function useClearAll() {
  const qc = useQueryClient();
  return useMutation({ mutationFn: () => api.deleteAll(), onSuccess: () => qc.invalidateQueries() });
}
