// Barrel re-export of the domain API clients (CONVENTIONS frontend §6).

export { client } from './core/client';
export type { ApiError, ApiResponse } from './core/types';
export { authApi } from './auth';
export type { LoginPayload, RegisterPayload } from './auth';
export { sourcesApi } from './sources';
export type { SourceInfo } from './sources';
export { applicationsApi } from './applications';
export type {
  Application,
  ApplicationStage,
  ApplicationStatus,
  ApplicationFunnelCounts,
  ApplicationFunnelData,
} from './applications';
export { aiApi } from './ai';
export type { MatchResult } from './ai';
export { analyticsApi } from './analytics';
export type { OverviewData, FunnelStage, AnalyticsFunnelData } from './analytics';
export { notificationsApi } from './notifications';
export type { Notification, UnreadCount, NotificationType, ReadAllResult } from './notifications';
export { interviewApi } from './interview';
export type {
  InterviewSession,
  InterviewSessionSummary,
  InterviewQuestion,
  InterviewFeedback,
  PrepPayload,
  FeedbackPayload,
} from './interview';
export { credentialsApi } from './credentials';
export { settingsApi } from './settings';
export type { UpdateProfilePayload } from './settings';
export type { Credential, CreateCredentialPayload, CredentialKind, CredentialStatus } from './credentials';
export { resumesApi } from './resumes';
export type {
  ResumeSummary,
  ResumeDetail,
  ResumeParsed,
  ResumeContacts,
  ResumeExperience,
  ResumeTemplate,
  AtsIssue,
  AtsCheckResult,
  ResumeAnalysis,
} from './resumes';
export { chatApi } from './chat';
export type {
  ChatConversationSummary,
  ChatMessage,
  ChatRole,
  ConversationDetail,
  CreateConversationPayload,
  SendMessagePayload,
} from './chat';
export { complianceApi } from './compliance';
export type {
  ConsentType,
  Consent,
  ConsentPayload,
  AuditEntry,
} from './compliance';
