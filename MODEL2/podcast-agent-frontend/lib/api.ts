/**
 * Thin wrapper around the backend's REST endpoints.
 *
 * Why this file exists: every other component should call createJob() /
 * getJob(), never fetch() directly. That way if the API's base URL,
 * error handling, or request shape ever changes, there's exactly one
 * place to update it.
 */

import { JobCreateResponse, JobResponse, JobListItem, VoiceOption } from "./types";
const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export async function createJob(url: string, voiceId: string): Promise<JobCreateResponse> {
  const res = await fetch(`${API_BASE_URL}/jobs`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url, voice_id: voiceId }),
  });

  if (!res.ok) {
    const detail = await res.json().catch(() => null);
    throw new ApiError(
      detail?.detail || `Failed to create job (status ${res.status})`,
      res.status
    );
  }

  return res.json();
}

export async function getJob(jobId: string): Promise<JobResponse> {
  const res = await fetch(`${API_BASE_URL}/jobs/${jobId}`);

  if (!res.ok) {
    const detail = await res.json().catch(() => null);
    throw new ApiError(
      detail?.detail || `Failed to fetch job (status ${res.status})`,
      res.status
    );
  }

  return res.json();
}

export async function listJobs(limit = 20): Promise<JobListItem[]> {
  const res = await fetch(`${API_BASE_URL}/jobs?limit=${limit}`);

  if (!res.ok) {
    const detail = await res.json().catch(() => null);
    throw new ApiError(
      detail?.detail || `Failed to fetch job history (status ${res.status})`,
      res.status
    );
  }

  return res.json();
}

export async function listVoices(): Promise<VoiceOption[]> {
  const res = await fetch(`${API_BASE_URL}/voices`);

  if (!res.ok) {
    const detail = await res.json().catch(() => null);
    throw new ApiError(
      detail?.detail || `Failed to fetch voices (status ${res.status})`,
      res.status
    );
  }

  return res.json();
}
/** Builds the absolute audio URL for a job's generated podcast file. */
export function resolveAudioUrl(audioUrl: string | null): string | null {
  if (!audioUrl) return null;
  return `${API_BASE_URL}${audioUrl}`;
}

/** Builds the WebSocket URL for a given job id. */
export function buildJobSocketUrl(jobId: string): string {
  const wsBase = API_BASE_URL.replace(/^http/, "ws");
  return `${wsBase}/ws/jobs/${jobId}`;
}
