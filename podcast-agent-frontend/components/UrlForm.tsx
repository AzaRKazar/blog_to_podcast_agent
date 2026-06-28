"use client";

import { useState, useEffect, FormEvent } from "react";
import { listVoices } from "@/lib/api";
import { VoiceOption } from "@/lib/types";

interface UrlFormProps {
  onSubmit: (url: string, voiceId: string) => void;
  disabled: boolean;
}

export function UrlForm({ onSubmit, disabled }: UrlFormProps) {
  const [url, setUrl] = useState("");
  const [validationError, setValidationError] = useState<string | null>(null);
  const [voices, setVoices] = useState<VoiceOption[]>([]);
  const [selectedVoiceId, setSelectedVoiceId] = useState<string>("");

  // Fetch the preset voice list once, on mount. The backend is the single
  // source of truth for which voices exist (see app/voices.py) - we don't
  // hardcode a second copy of this list here.
  useEffect(() => {
    listVoices()
      .then((fetched) => {
        setVoices(fetched);
        if (fetched.length > 0) {
          setSelectedVoiceId(fetched[0].voice_id);
        }
      })
      .catch(() => {
        // If this fails (backend down, etc.), the dropdown just stays
        // empty - the user will see the issue clearly when they try to
        // submit, rather than us guessing a fallback voice_id here.
      });
  }, []);
 function handleSubmit(e: FormEvent) {
    e.preventDefault();

    const trimmed = url.trim();
    if (!trimmed) {
      setValidationError("Please enter a blog URL");
      return;
    }
    try {
      new URL(trimmed); // throws if not a valid absolute URL
    } catch {
      setValidationError("That doesn't look like a valid URL (include https://)");
      return;
    }
    if (!selectedVoiceId) {
      setValidationError("Please select a voice");
      return;
    }

    setValidationError(null);
    onSubmit(trimmed, selectedVoiceId);
  }return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-4">
      <div className="flex flex-col gap-2">
        <label htmlFor="blog-url" className="text-xs font-sans uppercase tracking-wide text-muted">
          Source manuscript
        </label>
        <div className="flex gap-2">
          <input
            id="blog-url"
            type="text"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://example.com/some-post"
            disabled={disabled}
            className="flex-1 rounded border border-line bg-white px-3 py-2.5 text-sm font-sans text-ink
                       focus:outline-none focus:ring-2 focus:ring-ribbon
                       disabled:bg-line/30 disabled:text-muted"
          />
          <button
            type="submit"
            disabled={disabled}
            className="rounded bg-signal px-5 py-2.5 text-sm font-sans font-medium text-paper
                       hover:opacity-90 disabled:bg-muted disabled:cursor-not-allowed
                       transition-opacity"
          >
            Generate
          </button>
        </div>
      </div>

      <div className="flex flex-col gap-2">
        <label htmlFor="voice-select" className="text-xs font-sans uppercase tracking-wide text-muted">
          Narrator
        </label>
        <select
          id="voice-select"
          value={selectedVoiceId}
          onChange={(e) => setSelectedVoiceId(e.target.value)}
          disabled={disabled || voices.length === 0}
          className="rounded border border-line bg-white px-3 py-2.5 text-sm font-sans text-ink
                     focus:outline-none focus:ring-2 focus:ring-ribbon
                     disabled:bg-line/30 disabled:text-muted"
        >
          {voices.length === 0 && <option>Loading voices…</option>}
          {voices.map((voice) => (
            <option key={voice.voice_id} value={voice.voice_id}>
              {voice.name} — {voice.description}
            </option>
          ))}
        </select>
      </div>

      {validationError && (
        <p className="text-sm font-sans text-signal">{validationError}</p>
      )}
    </form>
  );
}