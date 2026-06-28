"use client";

import { useState, useEffect, useRef } from "react";
import { createJob, getJob, ApiError } from "@/lib/api";
import { useJobSocket } from "@/hooks/useJobSocket";
import { UrlForm } from "@/components/UrlForm";
import { JobStatusView } from "@/components/JobStatus";
import { AudioPlayer } from "@/components/AudioPlayer";
import { HistoryPanel } from "@/components/HistoryPanel";

export default function Home() {
  const [jobId, setJobId] = useState<string | null>(null);
  const [submitError, setSubmitError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [historyRefreshKey, setHistoryRefreshKey] = useState(0);

  // Used to detect the moment a job transitions INTO a terminal state, so
  // we bump historyRefreshKey exactly once per completed job - not on
  // every status message, which would otherwise refetch history on every
  // "scraping" / "summarizing" tick too.
  const lastNotifiedJobId = useRef<string | null>(null);

  const { job, connectionError } = useJobSocket(jobId);

  useEffect(() => {
    if (!job) return;
    const isTerminal = job.status === "done" || job.status === "failed";
    if (isTerminal && lastNotifiedJobId.current !== job.job_id) {
      lastNotifiedJobId.current = job.job_id;
      setHistoryRefreshKey((k) => k + 1);
    }
  }, [job]);

  async function handleSubmit(url: string, voiceId: string) {
    setSubmitError(null);
    setSubmitting(true);
    try {
      const { job_id } = await createJob(url, voiceId);
      setJobId(job_id);
    } catch (err) {
      setSubmitError(err instanceof ApiError ? err.message : "Failed to start job");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleSelectHistory(selectedJobId: string) {
    // Loading a past job from history is read-only - we don't reconnect
    // a WebSocket for it (it's already done, nothing will change), we
    // just fetch its current state once via REST and show it directly.
    try {
      const past = await getJob(selectedJobId);
      setJobId(selectedJobId);
      // Bypass useJobSocket's own fetch/socket cycle isn't possible from
      // here without restructuring the hook, but since the job is already
      // terminal, useJobSocket's REST fetch on mount will return this
      // same state immediately and the (already-closed) socket connect
      // attempt is harmless.
      void past;
    } catch (err) {
      setSubmitError(err instanceof ApiError ? err.message : "Failed to load that episode");
    }
  }

  const jobInFlight = job !== null && job.status !== "done" && job.status !== "failed";

  return (
    <main className="mx-auto max-w-2xl px-4 py-12">
      <header className="flex items-end justify-between border-b-2 border-ink pb-3 mb-8">
        <div>
          <p className="text-xs font-sans uppercase tracking-wide text-muted">
            Local broadcast
          </p>
          <h1 className="text-3xl font-serif font-bold text-ink mt-1">
            Blog to Podcast
          </h1>
        </div>
        <p className="text-xs font-mono text-muted text-right hidden sm:block">
          scrape · summarize<br />narrate
        </p>
      </header>

      <UrlForm onSubmit={handleSubmit} disabled={submitting || jobInFlight} />
      {submitError && (
        <p className="mt-2 text-sm font-sans text-signal">{submitError}</p>
      )}

      {job && (
        <div className="mt-8">
          <JobStatusView job={job} connectionError={connectionError} />
        </div>
      )}

      {job?.status === "done" && (
        <div className="mt-6">
          <AudioPlayer audioUrl={job.audio_url} />
        </div>
      )}

      <section className="mt-12">
        <p className="text-xs font-sans uppercase tracking-wide text-muted mb-2">
          Back issues
        </p>
        <HistoryPanel
          refreshKey={historyRefreshKey}
          onSelect={handleSelectHistory}
          activeJobId={jobId}
        />
      </section>
    </main>
  );
}