import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Interview API - wired to live contract in API_CONTRACT.md:
// GET  /interview/sessions           -> [{id,resume_id,vacancy_title,model,question_count}]
// POST /interview/prep               REQ {resume_id,vacancy_title,vacancy_text} -> session with questions:[]
// GET  /interview/sessions/{id}      -> session with questions:[]
// POST /interview/sessions/{id}/feedback  REQ {question,answer} -> {id,model,feedback}

export interface InterviewSessionSummary {
  id: string;
  resume_id: string;
  vacancy_title: string;
  model: string;
  question_count: number;
}

export interface InterviewQuestion {
  id?: string;
  question: string;
}

export interface InterviewSession {
  id: string;
  resume_id: string;
  vacancy_title: string;
  vacancy_text?: string;
  model: string;
  questions: InterviewQuestion[];
}

export interface InterviewFeedback {
  id: string;
  model: string;
  feedback: string;
}

export interface PrepPayload {
  resume_id: string;
  vacancy_title: string;
  vacancy_text: string;
}

export interface FeedbackPayload {
  question: string;
  answer: string;
}

export const interviewApi = {
  listSessions: () =>
    client.get<ApiResponse<InterviewSessionSummary[]>>('/interview/sessions'),

  prep: (data: PrepPayload) =>
    client.post<ApiResponse<InterviewSession>>('/interview/prep', data),

  getSession: (id: string) =>
    client.get<ApiResponse<InterviewSession>>(`/interview/sessions/${id}`),

  submitFeedback: (id: string, data: FeedbackPayload) =>
    client.post<ApiResponse<InterviewFeedback>>(`/interview/sessions/${id}/feedback`, data),
};
