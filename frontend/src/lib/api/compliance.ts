import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Compliance API - append-only audit journal:
// GET  /compliance/audit  -> [{id,action,entity_type,entity_id,meta,created_at}]

export interface AuditEntry {
  id: string;
  action: string;
  entity_type: string;
  entity_id: string;
  meta: Record<string, unknown> | null;
  created_at: string;
}

export const complianceApi = {
  listAudit: () =>
    client.get<ApiResponse<AuditEntry[]>>('/compliance/audit'),
};
