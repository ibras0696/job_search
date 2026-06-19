import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Applications API stub (docs/api/applications.md). Implemented in Sprint 1.

export type ApplicationStatus =
  | 'draft'
  | 'sent'
  | 'viewed'
  | 'replied'
  | 'invited'
  | 'rejected'
  | 'failed';

export interface Application {
  id: string;
  vacancyId: string;
  status: ApplicationStatus;
  sentAt: string | null;
}

export const applicationsApi = {
  list: () => client.get<ApiResponse<Application[]>>('/applications'),
  get: (id: string) => client.get<ApiResponse<Application>>(`/applications/${id}`),
};
