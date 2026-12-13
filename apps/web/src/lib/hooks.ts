import { useQuery } from "@tanstack/react-query";
import { api } from "./api";

export const useOverview = () => useQuery({ queryKey: ["overview"], queryFn: api.overview });
export const useDocuments = (p: { status?: string; category?: string; q?: string } = {}) => useQuery({ queryKey: ["documents", p], queryFn: () => api.documents(p) });
export const useResult = (id: string) => useQuery({ queryKey: ["result", id], queryFn: () => api.result(id) });
export const useRecovery = (id: string) => useQuery({ queryKey: ["recovery", id], queryFn: () => api.recovery(id) });
export const useReview = () => useQuery({ queryKey: ["review"], queryFn: api.review });
export const useReports = () => useQuery({ queryKey: ["reports"], queryFn: api.reports });
