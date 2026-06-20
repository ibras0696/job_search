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
  ApplicationStatus,
  ApplicationDetail,
  ApplicationListItem,
  ApplicationVacancy,
  ApplicationEvent,
  ApplicationMessage,
  FollowupSettings,
  FollowupAttempt,
  FunnelData,
  FunnelColumn,
} from './applications';
export { aiApi } from './ai';
export type { MatchResult } from './ai';
export { analyticsApi } from './analytics';
export type { KpiCard, OverviewData, FunnelStage, PlatformStat } from './analytics';
export { notificationsApi } from './notifications';
export type { Notification, NotificationPage, UnreadCount, NotificationType, NotificationTone } from './notifications';
export { interviewApi } from './interview';
export type {
  InterviewSession,
  InterviewSessionDetail,
  InterviewQuestion,
  InterviewQA,
  InterviewFeedback,
  CreateSessionPayload,
  AnswerPayload,
  QuestionKind,
  SessionMode,
  SessionStatus,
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
  ChatConversation,
  ChatMessage,
  ChatRole,
  ConversationDetail,
  CreateConversationPayload,
  SendMessagePayload,
} from './chat';
export { complianceApi } from './compliance';
export type {
  PolicyInfo,
  ConsentRecord,
  ConsentPayload,
} from './compliance';
