import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Credentials API -- wired to the LIVE backend contract captured in API_CONTRACT.md.
// GET/POST/PATCH/DELETE /api/v1/credentials + POST /api/v1/credentials/{id}/test.

export type CredentialKind = 'source' | 'llm';

export interface Credential {
  id: string;
  kind: CredentialKind;
  provider: string;
  masked: string | null;
  is_valid: boolean;
  meta: Record<string, unknown> | null;
}

export interface CreateCredentialPayload {
  kind: CredentialKind;
  provider: string;
  payload: Record<string, string>;
  meta?: Record<string, unknown>;
}

export interface UpdateCredentialPayload {
  payload?: Record<string, string>;
  meta?: Record<string, unknown>;
}

export interface TestCredentialResult {
  id: string;
  is_valid: boolean;
  detail: string | null;
}

// Backward-compatible alias -- index.ts re-exports CredentialStatus by name.
/** @deprecated use is_valid boolean on Credential */
export type CredentialStatus = 'valid' | 'invalid' | 'not_connected';

export const credentialsApi = {
  list: () => client.get<ApiResponse<Credential[]>>('/credentials'),
  create: (data: CreateCredentialPayload) =>
    client.post<ApiResponse<Credential>>('/credentials', data),
  update: (id: string, data: UpdateCredentialPayload) =>
    client.patch<ApiResponse<Credential>>(`/credentials/${id}`, data),
  remove: (id: string) => client.delete<ApiResponse<Record<string, never>>>(`/credentials/${id}`),
  test: (id: string) => client.post<ApiResponse<TestCredentialResult>>(`/credentials/${id}/test`),
};
