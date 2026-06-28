"use client";

/**
 * useJobSocket: subscribes to live status updates for a job over WebSocket,
 * with a REST fallback so the UI never gets stuck if the socket drops.
 *
 * Design notes (this is the trickiest part of the whole frontend, worth
 * reading carefully):
 *
 * 1. On mount, we immediately fetch the job's current state via REST
 *    (getJob). This guarantees we show *something* correct even before
 *    the socket connects - mirrors the same "snapshot first" pattern the
 *    backend uses when a socket connects (see backend app/routers/jobs.py).
 *
 * 2. We then open a WebSocket. Every message received replaces our local
 *    state wholesale - the backend always sends the FULL job state, not a
 *    diff, so there's no merging logic to get wrong.
 *
 * 3. If the socket closes unexpectedly (not because the job finished),
 *    we fall back to polling GET /jobs/{id} every few seconds. This means
 *    a flaky connection degrades the experience (less "live") but never
 *    breaks it (you still get the result).
 *
 * 4. We stop everything (close socket, stop polling) once the job reaches
 *    a terminal state ("done" or "failed") - no point keeping a connection
 *    open for a job that will never change again.
 */

import { useEffect, useRef, useState } from "react";
import { JobResponse } from "@/lib/types";
import { getJob, buildJobSocketUrl } from "@/lib/api";

const POLL_INTERVAL_MS = 3000;

function isTerminal(status: JobResponse["status"]) {
  return status === "done" || status === "failed";
}

export function useJobSocket(jobId: string | null) {
  const [job, setJob] = useState<JobResponse | null>(null);
  const [connectionError, setConnectionError] = useState<string | null>(null);
  const pollIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const socketRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    // Nothing to track yet - don't touch state here. The hook's consumer
    // is expected to treat `job === null` as "no job yet" by itself
    // (the initial useState value already covers that), so there's
    // nothing to reset.
    if (!jobId) {
      return;
    }

    // TypeScript can't tell that `jobId` stays non-null inside the nested
    // closures below (startPolling, the socket callbacks) just from the
    // guard above - it only narrows within this immediate scope. Capturing
    // it in a new const here gives every closure below a value TypeScript
    // can verify is always a string, not string | null.
    const currentJobId: string = jobId;

    let cancelled = false;

    function stopPolling() {
      if (pollIntervalRef.current) {
        clearInterval(pollIntervalRef.current);
        pollIntervalRef.current = null;
      }
    }

    function startPolling() {
      stopPolling();
      pollIntervalRef.current = setInterval(async () => {
        try {
          const latest = await getJob(currentJobId);
          if (cancelled) return;
          setJob(latest);
          if (isTerminal(latest.status)) {
            stopPolling();
          }
        } catch {
          // Transient errors while polling are not fatal - just try again
          // on the next interval tick.
        }
      }, POLL_INTERVAL_MS);
    }

    // Step 1: fetch current state immediately so the UI has something
    // correct to show right away, independent of the socket's timing.
    getJob(currentJobId)
      .then((initial) => {
        if (!cancelled) setJob(initial);
      })
      .catch((err) => {
        if (!cancelled) setConnectionError(err.message);
      });

    // Step 2: open the live socket.
    const socket = new WebSocket(buildJobSocketUrl(currentJobId));
    socketRef.current = socket;

    socket.onmessage = (event) => {
      if (cancelled) return;
      const data: JobResponse = JSON.parse(event.data);
      setJob(data);
      if (isTerminal(data.status)) {
        socket.close();
      }
    };

    socket.onerror = () => {
      if (cancelled) return;
      setConnectionError("Live connection lost - falling back to polling");
    };

    socket.onclose = () => {
      if (cancelled) return;
      // If the job isn't done yet, the socket closing is unexpected
      // (server restart, network blip, etc.) - fall back to polling so
      // the user still eventually sees the result.
      setJob((current) => {
        if (current && !isTerminal(current.status)) {
          startPolling();
        }
        return current;
      });
    };

    return () => {
      cancelled = true;
      stopPolling();
      socket.close();
    };
  }, [jobId]);

  return { job, connectionError };
}
