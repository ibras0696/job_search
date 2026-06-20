import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Compliance API - wired to:
// GET  /api/v1/compliance/policy      - current policy version
// POST /api/v1/compliance/consent     - record consent
// POST /api/v1/compliance/export      - request personal data export
// POST /api/v1/compliance/erase       - request account erasure

export interface PolicyInfo {
  version: string;
  effective_date: string;
  content: string | null;
}

export interface ConsentRecord {
  id: string;
  type: 'pdn_processing' | 'privacy_policy';
  policy_version: string;
  granted_at: string;
  revoked_at: string | null;
}

export interface ConsentPayload {
  type: 'pdn_processing' | 'privacy_policy';
  policy_version: string;
}

export const complianceApi = {
  getPolicy: () =>
    client.get<ApiResponse<PolicyInfo>>('/compliance/policy'),

  recordConsent: (payload: ConsentPayload) =>
    client.post<ApiResponse<ConsentRecord>>('/compliance/consent', payload),

  requestExport: () =>
    client.post<ApiResponse<{ task_id: string }>>('/compliance/export', {}),

  requestErase: () =>
    client.post<ApiResponse<{ task_id: string }>>('/compliance/erase', {}),
};
