import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Credentials API — wired to POST/GET/PATCH/DELETE /api/v1/credentials
// and POST /api/v1/credentials/{id}/test (TZ §5.3, docs/api/credentials.md).

export type CredentialKind = 'source' | 'llm';

export type CredentialStatus = 'valid' | 'invalid' | 'not_connected';

export interface Credential {
  id: string;
  kind: CredentialKind;
  provider: string;
  last4: string | null;
  isValid: boolean;
  meta: {
    baseUrl?: string;
    model?: string;
    scopes?: string[];
    expiresAt?: string;
    isDefault?: boolean;
    authType?: 'oauth2' | 'api_key';
    note?: string;
  };
}

export interface CreateCredentialPayload {
  kind: CredentialKind;
  provider: string;
  payload: Record<string, string>;
}

export const credentialsApi = {
  list: () => client.get<ApiResponse<Credential[]>>('/credentials'),
  create: (data: CreateCredentialPayload) =>
    client.post<ApiResponse<Credential>>('/credentials', data),
  update: (id: string, data: Partial<CreateCredentialPayload>) =>
    client.patch<ApiResponse<Credential>>(`/credentials/${id}`, data),
  remove: (id: string) => client.delete<ApiResponse<null>>(`/credentials/${id}`),
  test: (id: string) => client.post<ApiResponse<{ ok: boolean; message: string }>>(`/credentials/${id}/test`),
  oauthStart: (provider: string) =>
    client.get<ApiResponse<{ url: string }>>(`/credentials/oauth/${provider}/start`),
};
