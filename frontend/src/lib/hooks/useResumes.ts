import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { resumesApi } from '@/lib/api/resumes';
import type { AuthorResumePayload, CreateResumePayload, UpdateResumePayload } from '@/lib/api/resumes';

// Hook for GET /api/v1/resumes - list of all resumes.
export function useResumes() {
  return useQuery({
    queryKey: ['resumes'],
    queryFn: () => resumesApi.list().then((r) => r.data?.data ?? []),
    staleTime: 60 * 1000,
  });
}

// Hook for GET /api/v1/resumes/{id} - single resume detail.
export function useResumeDetail(id: string | null) {
  return useQuery({
    queryKey: ['resumes', id],
    queryFn: () => resumesApi.get(id!).then((r) => r.data?.data ?? null),
    enabled: id !== null,
    staleTime: 60 * 1000,
  });
}

// Mutation for POST /api/v1/resumes - create a resume.
export function useCreateResume() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: CreateResumePayload) =>
      resumesApi.create(data).then((r) => r.data?.data ?? null),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['resumes'] });
    },
  });
}

// Mutation for PATCH /api/v1/resumes/{id} - update a resume.
export function useUpdateResume() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, data }: { id: string; data: UpdateResumePayload }) =>
      resumesApi.update(id, data).then((r) => r.data?.data ?? null),
    onSuccess: (_data, { id }) => {
      void qc.invalidateQueries({ queryKey: ['resumes', id] });
      void qc.invalidateQueries({ queryKey: ['resumes'] });
    },
  });
}

// Mutation for DELETE /api/v1/resumes/{id} - remove a resume.
export function useDeleteResume() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => resumesApi.remove(id).then((r) => r.data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['resumes'] });
    },
  });
}

// Mutation for POST /api/v1/resumes/{id}/analyze - AI analysis (needs an llm credential).
export function useAnalyzeResume() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => resumesApi.analyze(id).then((r) => r.data?.data ?? null),
    onSuccess: (_data, id) => {
      void qc.invalidateQueries({ queryKey: ['resumes', id] });
    },
  });
}

// Mutation for POST /api/v1/resumes/author - AI builds the canonical resume from
// free text (needs an llm credential).
export function useAuthorResume() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: AuthorResumePayload) =>
      resumesApi.author(data).then((r) => r.data?.data ?? null),
    onSuccess: (data) => {
      void qc.invalidateQueries({ queryKey: ['resumes'] });
      if (data?.id) void qc.invalidateQueries({ queryKey: ['resumes', data.id] });
    },
  });
}

// Resume platforms (hh.ru, later others): status + pull/import/push.
export function useResumePlatforms() {
  return useQuery({
    queryKey: ['resumes', 'platforms'],
    queryFn: () => resumesApi.listPlatforms().then((r) => r.data?.data ?? []),
    staleTime: 60 * 1000,
  });
}

// The resumes the owner keeps ON a platform (hh.ru may have several) - lets the
// user choose which one to Pull/import. Fetched lazily when a platform is opened.
export function usePlatformResumes(name: string | null) {
  return useQuery({
    queryKey: ['resumes', 'platforms', name, 'list'],
    queryFn: () => resumesApi.listPlatformResumes(name!).then((r) => r.data?.data ?? []),
    enabled: name !== null,
    staleTime: 60 * 1000,
  });
}

export function usePullPlatform() {
  return useMutation({
    mutationFn: ({ name, resumeHash }: { name: string; resumeHash?: string }) =>
      resumesApi.pullPlatform(name, resumeHash).then((r) => r.data?.data ?? null),
  });
}

export function useImportPlatform() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ name, resumeId, resumeHash }: { name: string; resumeId?: string; resumeHash?: string }) =>
      resumesApi.importPlatform(name, resumeId, resumeHash).then((r) => r.data?.data ?? null),
    onSuccess: () => { void qc.invalidateQueries({ queryKey: ['resumes'] }); },
  });
}

export function usePushPlatform() {
  return useMutation({
    mutationFn: ({ name, resumeId, resumeHash }: { name: string; resumeId?: string; resumeHash?: string }) =>
      resumesApi.pushPlatform(name, resumeId, resumeHash).then((r) => r.data?.data ?? null),
  });
}
