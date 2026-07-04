import { useMemo, useRef, useState } from "react";
import { Play, Pause, Film, Sparkles, Loader2 } from "lucide-react";
import { api, streamUrl, fmtTimeMs, fmtTime } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";

const CAPTION_STYLES = {
  youtube: "text-[17px] font-medium",
  tiktok: "text-[22px] font-bold tracking-wide",
  documentary: "text-[15px] font-normal",
  minimal: "text-[14px] font-normal",
};

export default function VideoStage({
  videoRef, media, currentTime, captionSettings, captionBlocks, placements, jobs, projectId, onGenerated,
}) {
  const [playing, setPlaying] = useState(false);
  const [genLoading, setGenLoading] = useState(false);
  const brollRef = useRef(null);

  const currentBlock = useMemo(() => {
    if (!captionSettings.enabled || !captionBlocks.length) return null;
    return captionBlocks.find((b) => currentTime >= b.start && currentTime <= b.end + 0.15) || null;
  }, [captionBlocks, currentTime, captionSettings.enabled]);

  const activePlacement = useMemo(
    () => (placements || []).find((p) => currentTime >= p.start && currentTime <= p.start + p.duration),
    [placements, currentTime]
  );

  const togglePlay = () => {
    const v = videoRef.current;
    if (!v) return;
    if (v.paused) { v.play(); } else { v.pause(); }
  };

  const generateDemo = async () => {
    setGenLoading(true);
    try {
      await api.post(`/projects/${projectId}/sample`);
      toast.info("Generating demo footage — this takes ~30s");
      onGenerated && onGenerated();
    } catch {
      toast.error("Could not start demo generation");
    } finally {
      setGenLoading(false);
    }
  };

  if (!media) {
    const sampleRunning = jobs.some((j) => j.type === "sample");
    return (
      <div className="flex-1 grid place-items-center bg-[hsl(var(--surface-0))] p-6">
        <div className="text-center max-w-md">
          <div className="w-16 h-16 rounded-2xl bg-[hsl(var(--surface-2))] grid place-items-center mx-auto mb-4">
            <Film className="w-7 h-7 text-muted-foreground" />
          </div>
          <h2 className="text-lg font-medium mb-2">No footage yet</h2>
          <p className="text-sm text-muted-foreground mb-5">
            Upload a video in the Media panel, or generate synthetic demo footage (speech + silences + a retake) to try every agent.
          </p>
          <Button data-testid="generate-demo-button" onClick={generateDemo} disabled={genLoading || sampleRunning} className="gap-2">
            {sampleRunning ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
            {sampleRunning ? "Generating demo…" : "Generate demo footage"}
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 flex flex-col bg-[hsl(var(--surface-0))] min-h-0">
      <div className="flex-1 grid place-items-center p-4 min-h-0">
        <div className="relative w-full max-w-[860px] max-h-full aspect-video rounded-xl overflow-hidden bg-black shadow-[0_12px_40px_hsla(0,0%,0%,0.45)]">
          <video
            key={media.id}
            ref={videoRef}
            data-testid="editor-video-player"
            src={streamUrl(media.id)}
            className="w-full h-full object-contain cursor-pointer"
            onClick={togglePlay}
            onPlay={() => setPlaying(true)}
            onPause={() => setPlaying(false)}
            playsInline
          />

          {/* agent badges */}
          {jobs.length > 0 && (
            <div data-testid="editor-video-agent-badges" className="absolute top-3 left-3 flex gap-2">
              {jobs.map((j) => (
                <span key={j.id} className="px-2 py-1 rounded-md bg-black/60 backdrop-blur text-primary font-mono text-[11px] animate-pulse">
                  {j.type} {Math.round((j.progress || 0) * 100)}%
                </span>
              ))}
            </div>
          )}

          {/* b-roll PiP overlay */}
          {activePlacement && (
            <div className="absolute top-3 right-3 w-[28%] rounded-lg overflow-hidden border border-primary/50 shadow-lg">
              <video
                ref={brollRef}
                src={streamUrl(activePlacement.broll_media_id)}
                className="w-full aspect-video object-cover"
                autoPlay
                muted
                loop
                playsInline
              />
              <div className="absolute bottom-0 inset-x-0 bg-black/60 px-2 py-0.5 font-mono text-[10px] text-primary">B-ROLL</div>
            </div>
          )}

          {/* caption overlay */}
          {currentBlock && (
            <div data-testid="editor-caption-overlay" className="absolute inset-x-0 bottom-6 px-6 pointer-events-none">
              <div className={`mx-auto max-w-[85%] text-center caption-shadow text-white ${CAPTION_STYLES[captionSettings.preset] || CAPTION_STYLES.youtube} ${captionSettings.preset !== "minimal" ? "rounded-lg bg-black/55 backdrop-blur-sm px-4 py-2" : ""}`}>
                {captionSettings.preset === "tiktok" ? (
                  currentBlock.words.map((w, i) => (
                    <span key={i} className={currentTime >= w.start ? "text-primary" : "text-white"}>
                      {w.word}{" "}
                    </span>
                  ))
                ) : (
                  currentBlock.text
                )}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* transport */}
      <div className="h-12 shrink-0 flex items-center gap-3 px-4 border-t border-border/60 bg-[hsl(var(--surface-1))]">
        <Button data-testid="editor-play-button" variant="secondary" size="icon" className="h-8 w-8" onClick={togglePlay}>
          {playing ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
        </Button>
        <span data-testid="editor-timecode" className="font-mono text-xs text-muted-foreground">
          {fmtTimeMs(currentTime)} <span className="text-muted-foreground/50">/ {fmtTime(media.duration)}</span>
        </span>
        {captionSettings.enabled && (
          <span className="ml-auto font-mono text-[11px] text-primary">CC · {captionSettings.preset}</span>
        )}
      </div>
    </div>
  );
}
