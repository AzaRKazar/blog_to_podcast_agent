import { resolveAudioUrl } from "@/lib/api";

interface AudioPlayerProps {
  audioUrl: string | null;
}

export function AudioPlayer({ audioUrl }: AudioPlayerProps) {
  const resolvedUrl = resolveAudioUrl(audioUrl);
  if (!resolvedUrl) return null;

  return (
    <div className="border-t-2 border-ink pt-4">
      <p className="text-xs font-sans uppercase tracking-wide text-muted mb-2">
        On air
      </p>
      <audio controls src={resolvedUrl} className="w-full" />
      <a href={resolvedUrl} download className="inline-block mt-3 text-sm font-sans text-ribbon hover:text-signal transition-colors">
        Download audio
      </a>
    </div>
  );
}