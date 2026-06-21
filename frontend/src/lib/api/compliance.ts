import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Compliance API - wired to live contract in API_CONTRACT.md:
// GET  /compliance/consents                    -> [{consent_type,granted,version,active,granted_at,revoked_at}]
// POST /compliance/consents                    REQ {consent_type,version,granted} -> consent
// POST /compliance/consents/{consent_type}/revoke -> consent
// GET  /compliance/audit                       -> [{id,action,entity_type,entity_id,meta,created_at}]

export type ConsentType = 'personal_data' | 'marketing' | 'auto_apply';

export interface Consent {
  consent_type: ConsentType;
  granted: boolean;
  version: string;
  active: boolean;
  granted_at: string | null;
  revoked_at: string | null;
}

export interface ConsentPayload {
  consent_type: ConsentType;
  version: string;
  granted: boolean;
}

export interface AuditEntry {
  id: string;
  action: string;
  entity_type: string;
  entity_id: string;
  meta: Record<string, unknown> | null;
  created_at: string;
}

export const complianceApi = {
  listConsents: () =>
    client.get<ApiResponse<Consent[]>>('/compliance/consents'),

  upsertConsent: (payload: ConsentPayload) =>
    client.post<ApiResponse<Consent>>('/compliance/consents', payload),

  revokeConsent: (consent_type: ConsentType) =>
    client.post<ApiResponse<Consent>>(`/compliance/consents/${consent_type}/revoke`),

  listAudit: () =>
    client.get<ApiResponse<AuditEntry[]>>('/compliance/audit'),
};
