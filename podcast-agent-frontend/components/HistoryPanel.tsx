"use client";

/**
 * HistoryPanel: shows past jobs fetched from GET /jobs, and lets the user
 * click one to load it back into view (without re-running the pipeline).
 *
 * Design note: this component owns its own fetch + refresh logic rather
 * than receiving the list as a prop. It re-fetches whenever `refreshKey`
 * changes - the parent page bumps that key each time a new job finishes,
 * so a freshly completed job appears in history without a manual reload.
 */

import { useEffect, useState } from "react";
import { listJobs } from "@/lib/api";
import { JobListItem } from "@/lib/types";

interface HistoryPanelProps {
  refreshKey: number;
  onSelect: (jobId: string) => void;
  activeJobId: string | null;
}

function timeAgo(isoDate: string): string {
  const diffMs = Date.now() - new Date(isoDate).getTime();
  const minutes = Math.floor(diffMs / 60000);
  if (minutes < 1) return "just now";
  if (minutes < 60) return `${minutes}m ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  return `${days}d ago`;
}

function hostnameOf(url: string): string {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return url;
  }
}

export function HistoryPanel({ refreshKey, onSelect, activeJobId }: HistoryPanelProps) {
  const [jobs, setJobs] = useState<JobListItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    listJobs()
      .then((fetched) => {
        if (!cancelled) setJobs(fetched);
      })
      .catch(() => {
        // History is a nice-to-have panel - if it fails to load, fail
        // quietly rather than blocking the rest of the page.
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [refreshKey]);

  if (loading && jobs.length === 0) {
    return <p className="text-xs font-sans text-muted">Loading back issues…</p>;
  }

  if (jobs.length === 0) {
    return <p className="text-xs font-sans text-muted">No past episodes yet.</p>;
  }

  return (
    <ul className="flex flex-col">
      {jobs.map((job) => {
        const isActive = job.job_id === activeJobId;
        return (
          <li key={job.job_id} className="border-b border-line last:border-b-0">
            <button
              onClick={() => onSelect(job.job_id)}
              className={`w-full flex items-center gap-3 py-2.5 text-left transition-colors
                          ${isActive ? "text-signal" : "text-ink hover:text-ribbon"}`}
            >
              <WaveformGlyph done={job.status === "done"} />
              <span className="flex-1 text-sm font-sans truncate">
                {hostnameOf(job.url)}
              </span>
              <span className="text-xs font-mono text-muted whitespace-nowrap">
                {timeAgo(job.created_at)}
              </span>
            </button>
          </li>
        );
      })}
    </ul>
  );
}

/** Small static waveform glyph used as a bullet, echoing the in-progress
 * waveform shown during audio generation - ties history visually back to
 * the pipeline's signature element. */
function WaveformGlyph({ done }: { done: boolean }) {
  const color = done ? "bg-ribbon" : "bg-muted";
  const heights = [5, 11, 7, 13];
  return (
    <span className="flex items-center gap-px h-3.5 shrink-0" aria-hidden="true">
      {heights.map((h, i) => (
        <span
          key={i}
          className={`w-0.5 rounded-sm ${color}`}
          style={{ height: `${h}px` }}
        />
      ))}
    </span>
  );
}