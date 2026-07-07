import { useMutation } from '@tanstack/react-query';
import { coverLetterApi } from '@/lib/api/coverLetter';
import type { CoverLetterRequest } from '@/lib/api/coverLetter';

export function useGenerateCoverLetter() {
  return useMutation({
    mutationFn: async (data: CoverLetterRequest) => {
      try {
        const res = await coverLetterApi.generate(data);
        if (!res.data.ok || !res.data.data) {
          throw new Error(res.data.error?.message ?? 'Не удалось сгенерировать письмо');
        }
        return res.data.data;
      } catch (err) {
        const response = (err as { response?: { data?: { error?: { message?: string } | null } } })?.response;
        const backendMessage = response?.data?.error?.message;
        if (backendMessage) throw new Error(backendMessage);
        throw err;
      }
    },
  });
}
