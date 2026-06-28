import { JobResponse, JobStatus } from "@/lib/types";

const STEPS: { status: JobStatus; label: string }[] = [
  { status: "scraping", label: "Scraping blog content" },
  { status: "summarizing", label: "Summarizing, local model" },
  { status: "generating_audio", label: "Generating audio" },
  { status: "done", label: "Done" },
];

/** Returns how far along the pipeline we are, for rendering step progress. */
function stepIndex(status: JobStatus): number {
  if (status === "pending") return -1;
  if (status === "failed") return -1;
  return STEPS.findIndex((s) => s.status === status);
}

interface JobStatusProps {
  job: JobResponse;
  connectionError: string | null;
}

export function JobStatusView({ job, connectionError }: JobStatusProps) {
  if (job.status === "failed") {
    return (
      <div className="border border-signal bg-signal/5 p-4">
        <p className="font-sans font-medium text-signal">Something went wrong</p>
        <p className="mt-1 text-sm font-sans text-ink/80">{job.error_message}</p>
      </div>
    );
  }

  const currentIndex = stepIndex(job.status);

  return (
    <div>
      <p className="text-xs font-sans uppercase tracking-wide text-muted mb-3">
        Production log
      </p>

      {connectionError && (
        <p className="text-xs font-sans text-signal mb-2">{connectionError}</p>
      )}

      <ul>
        {STEPS.map((step, i) => {
          const isComplete = currentIndex > i || job.status === "done";
          const isActive = currentIndex === i && job.status !== "done";
          const isPending = !isComplete && !isActive;
          const isLast = i === STEPS.length - 1;

          return (
            <li
              key={step.status}
              className={`flex items-center gap-4 py-2.5 ${!isLast ? "border-b border-line" : ""}`}
            >
              <span
                className={`font-mono text-xs w-5 ${
                  isComplete ? "text-ribbon" : isActive ? "text-signal" : "text-muted"
                }`}
              >
                {String(i + 1).padStart(2, "0")}
              </span>
              <span
                className={`flex-1 font-sans text-sm ${
                  isPending ? "text-muted" : "text-ink"
                } ${isActive ? "font-medium" : ""}`}
              >
                {step.label}
              </span>
              <StepIndicator isComplete={isComplete} isActive={isActive} />
            </li>
          );
        })}
      </ul>

      {job.summary_text && (
        <div className="mt-4 border-t border-line pt-3">
          <p className="text-xs font-sans uppercase tracking-wide text-muted mb-2">
            Summary
          </p>
          <p className="text-sm font-serif text-ink whitespace-pre-wrap leading-relaxed">
            {job.summary_text}
          </p>
        </div>
      )}
    </div>
  );
}

/** Right-hand marker for each production-log row: a checkmark once done,
 * an animated waveform while active (the signature element tying visual
 * progress to the actual subject - audio), or nothing while pending. */
function StepIndicator({ isComplete, isActive }: { isComplete: boolean; isActive: boolean }) {
  if (isComplete) {
    return <span className="text-ribbon text-base" aria-hidden="true">✓</span>;
  }
  if (isActive) {
    return <Waveform />;
  }
  return <span className="w-4" aria-hidden="true" />;
}

const WAVEFORM_BARS = [6, 14, 9, 16, 7, 11, 5];

function Waveform() {
  return (
    <span className="flex items-end gap-px h-4" aria-hidden="true">
      {WAVEFORM_BARS.map((h, i) => (
        <span
          key={i}
          className="w-0.5 bg-signal rounded-sm animate-waveform"
          style={{
            height: `${h}px`,
            animationDelay: `${i * 90}ms`,
          }}
        />
      ))}
    </span>
  );
}
