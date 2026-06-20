import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { resumesApi } from '@/lib/api/resumes';
import type { ResumeDetail } from '@/lib/api/resumes';

// Hook for GET /api/v1/resumes - list of all resumes.
export function useResumes() {
  return useQuery({
    queryKey: ['resumes'],
    queryFn: () => resumesApi.list().then((r) => r.data?.data ?? []),
    staleTime: 60 * 1000,
  });
}

// Hook for GET /api/v1/resumes/{id} - full resume detail.
export function useResumeDetail(id: string | null) {
  return useQuery({
    queryKey: ['resumes', id],
    queryFn: () => resumesApi.get(id!).then((r) => r.data?.data ?? null),
    enabled: id !== null,
    staleTime: 60 * 1000,
  });
}

// Mutation for POST /api/v1/resumes/{id}/analyze
export function useAnalyzeResume() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => resumesApi.analyze(id).then((r) => r.data?.data ?? null),
    onSuccess: (_data, id) => {
      void qc.invalidateQueries({ queryKey: ['resumes', id] });
    },
  });
}

// Mutation for POST /api/v1/resumes/{id}/ats-check
export function useAtsCheck() {
  return useMutation({
    mutationFn: (id: string) => resumesApi.atsCheck(id).then((r) => r.data?.data ?? null),
  });
}

// Mutation for POST /api/v1/resumes/{id}/export-pdf
export function useExportPdf() {
  return useMutation({
    mutationFn: ({ id, mode }: { id: string; mode: 'pretty' | 'ats' }) =>
      resumesApi.exportPdf(id, mode).then((r) => r.data?.data ?? null),
  });
}

// Mutation for PATCH /api/v1/resumes/{id}
export function useUpdateResume() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: Partial<ResumeDetail> }) =>
      resumesApi.update(id, data).then((r) => r.data?.data ?? null),
    onSuccess: (_data, { id }) => {
      void qc.invalidateQueries({ queryKey: ['resumes', id] });
      void qc.invalidateQueries({ queryKey: ['resumes'] });
    },
  });
}
