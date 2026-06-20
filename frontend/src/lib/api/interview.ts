import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Interview API wired to:
// POST /api/v1/interview/sessions          - start a session, AI generates questions
// GET  /api/v1/interview/sessions          - list all sessions
// GET  /api/v1/interview/sessions/{id}     - session detail with QA + feedback
// POST /api/v1/interview/sessions/{id}/answer - submit answer, receive feedback

export type QuestionKind = 'tech' | 'beh' | 'exp';
export type SessionMode = 'list' | 'dialog';
export type SessionStatus = 'active' | 'done';

export interface InterviewQuestion {
  id: string;
  kind: QuestionKind;
  question: string;
  order: number;
}

export interface InterviewQA {
  id: string;
  order: number;
  kind: QuestionKind;
  question: string;
  answer: string | null;
  feedback: InterviewFeedback | null;
  followup: string | null;
  parent_id: string | null;
}

export interface InterviewFeedback {
  score: number;
  score_label: string;
  what_good: string[];
  improve: string[];
  reference: string;
  followup_question: string | null;
}

export interface InterviewSession {
  id: string;
  role: string;
  stack: string[];
  mode: SessionMode;
  status: SessionStatus;
  created_at: string;
  questions?: InterviewQuestion[];
}

export interface InterviewSessionDetail {
  id: string;
  role: string;
  stack: string[];
  mode: SessionMode;
  status: SessionStatus;
  created_at: string;
  qa: InterviewQA[];
}

export interface CreateSessionPayload {
  vacancy_id?: string;
  application_id?: string;
  role?: string;
  stack?: string[];
  mode?: SessionMode;
}

export interface AnswerPayload {
  question_id: string;
  answer: string;
}

export const interviewApi = {
  createSession: (data: CreateSessionPayload) =>
    client.post<ApiResponse<InterviewSession>>('/interview/sessions', data),

  listSessions: () =>
    client.get<ApiResponse<InterviewSession[]>>('/interview/sessions'),

  getSession: (id: string) =>
    client.get<ApiResponse<InterviewSessionDetail>>(`/interview/sessions/${id}`),

  submitAnswer: (id: string, data: AnswerPayload) =>
    client.post<ApiResponse<InterviewFeedback>>(`/interview/sessions/${id}/answer`, data),
};
