import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Credentials API -- wired to the LIVE backend contract captured in API_CONTRACT.md.
// GET/POST/PATCH/DELETE /api/v1/credentials + POST /api/v1/credentials/{id}/test.

export type CredentialKind = 'source' | 'llm';

export interface Credential {
  id: string;
  kind: CredentialKind;
  provider: string;
  auth_type: string;
  masked: string | null;
  is_valid: boolean;
  is_default: boolean;
  meta: Record<string, unknown> | null;
}

export interface CreateCredentialPayload {
  kind: CredentialKind;
  provider: string;
  auth_type?: string;
  payload: Record<string, string>;
  meta?: Record<string, unknown>;
  is_default?: boolean;
}

export interface UpdateCredentialPayload {
  payload?: Record<string, string>;
  meta?: Record<string, unknown>;
  is_default?: boolean;
}

export interface TestCredentialResult {
  id: string;
  is_valid: boolean;
  detail: string | null;
}

export interface ImportOpenAiPayload {
  raw: string;
}

export interface OpenAiDeviceStart {
  device_code: string;
  user_code: string;
  verification_uri: string;
  verification_uri_complete: string | null;
  expires_in: number;
  interval: number;
}

// Backward-compatible alias -- index.ts re-exports CredentialStatus by name.
/** @deprecated use is_valid boolean on Credential */
export type CredentialStatus = 'valid' | 'invalid' | 'not_connected';

export const credentialsApi = {
  list: () => client.get<ApiResponse<Credential[]>>('/credentials'),
  create: (data: CreateCredentialPayload) =>
    client.post<ApiResponse<Credential>>('/credentials', data),
  importOpenAi: (data: ImportOpenAiPayload) =>
    client.post<ApiResponse<Credential>>('/credentials/import-openai', data),
  startOpenAiAccount: () =>
    client.post<ApiResponse<OpenAiDeviceStart>>('/credentials/openai-account/start'),
  importOpenAiAccount: (data: { raw: string; is_default?: boolean }) =>
    client.post<ApiResponse<Credential>>('/credentials/openai-account/import', data),
  pollOpenAiAccount: (data: { device_code: string; user_code?: string; is_default?: boolean }) =>
    client.post<ApiResponse<Credential | null>>('/credentials/openai-account/poll', data),
  update: (id: string, data: UpdateCredentialPayload) =>
    client.patch<ApiResponse<Credential>>(`/credentials/${id}`, data),
  remove: (id: string) => client.delete<ApiResponse<Record<string, never>>>(`/credentials/${id}`),
  test: (id: string) => client.post<ApiResponse<TestCredentialResult>>(`/credentials/${id}/test`),
};
