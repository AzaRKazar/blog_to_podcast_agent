/**
 * Shared types mirroring the backend's app/schemas.py and app/models.py.
 *
 * Why duplicate these by hand instead of generating them: for a learning
 * project, writing them out makes you actually look at the API contract.
 * (In a larger real project, you'd generate this file automatically from
 * the backend's OpenAPI schema at http://localhost:8000/openapi.json using
 * a tool like openapi-typescript - worth doing once this stabilizes.)
 */

export type JobStatus =
  | "pending"
  | "scraping"
  | "summarizing"
  | "generating_audio"
  | "done"
  | "failed";

export interface JobCreateResponse {
  job_id: string;
  status: JobStatus;
}

export interface JobResponse {
  job_id: string;
  url: string;
  status: JobStatus;
  voice_id: string;
  summary_text: string | null;
  audio_url: string | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

export interface JobListItem {
  job_id: string;
  url: string;
  status: JobStatus;
  audio_url: string | null;
  created_at: string;
}

export interface VoiceOption {
  voice_id: string;
  name: string;
  description: string;
}
