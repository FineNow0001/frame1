import { useCallback, useMemo, useRef } from "react";
import { X } from "lucide-react";
import { fmtTime } from "@/lib/api";

const LABEL_COLORS = {
  keep: "hsla(152,62%,42%,0.55)",
  uncertain: "hsla(43,96%,56%,0.55)",
  remove: "hsla(0,72%,51%,0.55)",
};

export default function Timeline({
  duration, currentTime, onSeek, silenceRun, captionBlocks, placements, brollMedia, peaks, onRemovePlacement,
}) {
  const containerRef = useRef(null);
  const dragging = useRef(false);

  const pct = (t) => (duration > 0 ? `${Math.max(0, Math.min(100, (t / duration) * 100))}%` : "0%");

  const seekFromEvent = useCallback((e) => {
    const el = containerRef.current;
    if (!el || !duration) return;
    const rect = el.getBoundingClientRect();
    const frac = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
    onSeek(frac * duration);
  }, [duration, onSeek]);

  const onPointerDown = (e) => {
    dragging.current = true;
    seekFromEvent(e);
    const move = (ev) => dragging.current && seekFromEvent(ev);
    const up = () => {
      dragging.current = false;
      window.removeEventListener("pointermove", move);
      window.removeEventListener("pointerup", up);
    };
    window.addEventListener("pointermove", move);
    window.addEventListener("pointerup", up);
  };

  const ticks = useMemo(() => {
    if (!duration) return [];
    const count = 8;
    return [...Array(count + 1)].map((_, i) => (duration * i) / count);
  }, [duration]);

  const brollName = (id) => brollMedia.find((b) => b.id === id)?.filename || "b-roll";

  return (
    <div data-testid="timeline-container" className="h-[230px] shrink-0 border-t border-border/60 bg-[hsl(var(--surface-1))] flex flex-col select-none">
      {/* ruler */}
      <div className="h-7 px-14 flex items-center border-b border-border/60">
        <div className="relative flex-1 h-full">
          {ticks.map((t, i) => (
            <span key={i} className="absolute top-1/2 -translate-y-1/2 -translate-x-1/2 font-mono text-[10px] text-muted-foreground" style={{ left: pct(t) }}>
              {fmtTime(t)}
            </span>
          ))}
        </div>
      </div>

      <div className="flex-1 flex min-h-0">
        {/* track labels */}
        <div className="w-14 shrink-0 flex flex-col gap-2 py-3 pl-2">
          <div className="h-10 flex items-center font-mono text-[10px] text-muted-foreground">V1</div>
          <div className="h-8 flex items-center font-mono text-[10px] text-muted-foreground">B</div>
          <div className="h-12 flex items-center font-mono text-[10px] text-muted-foreground">A1</div>
          <div className="h-8 flex items-center font-mono text-[10px] text-muted-foreground">CC</div>
        </div>

        {/* tracks */}
        <div ref={containerRef} className="relative flex-1 py-3 pr-3 cursor-col-resize" onPointerDown={onPointerDown}>
          <div className="flex flex-col gap-2 h-full">
            {/* V1 video with silence segments */}
            <div data-testid="timeline-track-video" className="relative h-10 rounded-lg bg-[hsla(188,60%,35%,0.25)] border border-border/60 overflow-hidden">
              {duration > 0 && silenceRun && silenceRun.intervals.map((iv, i) => (
                <div
                  key={i}
                  data-testid="timeline-segment"
                  className="absolute top-0.5 bottom-0.5 rounded-md border border-black/20"
                  title={`${iv.label} · ${fmtTime(iv.start)}–${fmtTime(iv.end)} · ${Math.round(iv.confidence * 100)}%`}
                  style={{
                    left: pct(iv.start),
                    width: `calc(${pct(iv.end)} - ${pct(iv.start)})`,
                    background: LABEL_COLORS[iv.label] || LABEL_COLORS.uncertain,
                    opacity: silenceRun.applied && iv.approved ? 1 : 0.75,
                    backgroundImage: silenceRun.applied && iv.approved
                      ? "repeating-linear-gradient(45deg, transparent 0 4px, rgba(0,0,0,0.35) 4px 8px)" : undefined,
                  }}
                />
              ))}
            </div>

            {/* B-roll */}
            <div className="relative h-8 rounded-lg bg-white/3 border border-border/60">
              {duration > 0 && (placements || []).map((p) => (
                <div
                  key={p.id}
                  data-testid="timeline-broll-placement"
                  className="group absolute top-0.5 bottom-0.5 rounded-md bg-[hsla(188,92%,45%,0.35)] border border-primary/50 px-1.5 flex items-center gap-1 overflow-hidden"
                  style={{ left: pct(p.start), width: `calc(${pct(p.start + p.duration)} - ${pct(p.start)})`, minWidth: 40 }}
                  onPointerDown={(e) => e.stopPropagation()}
                >
                  <span className="font-mono text-[10px] text-primary truncate">{brollName(p.broll_media_id)}</span>
                  <button
                    data-testid="timeline-broll-remove"
                    className="ml-auto opacity-0 group-hover:opacity-100 text-muted-foreground hover:text-destructive"
                    onClick={() => onRemovePlacement(p.id)}
                  >
                    <X className="w-3 h-3" />
                  </button>
                </div>
              ))}
            </div>

            {/* A1 waveform */}
            <div data-testid="timeline-track-audio" className="relative h-12 rounded-lg bg-white/3 border border-border/60 overflow-hidden flex items-center px-0.5">
              {peaks.length > 0 ? (
                <div className="flex items-center w-full h-full gap-px">
                  {peaks.map((p, i) => (
                    <div key={i} className="flex-1 rounded-sm" style={{ height: `${Math.max(6, p * 92)}%`, background: p > 0.5 ? "rgba(255,255,255,0.55)" : "rgba(255,255,255,0.33)" }} />
                  ))}
                </div>
              ) : (
                <div className="w-full text-center font-mono text-[10px] text-muted-foreground/60">no audio data</div>
              )}
            </div>

            {/* Captions */}
            <div data-testid="timeline-track-captions" className="relative h-8 rounded-lg bg-white/3 border border-border/60 overflow-hidden">
              {duration > 0 && captionBlocks.map((b, i) => {
                const active = currentTime >= b.start && currentTime <= b.end;
                return (
                  <div
                    key={i}
                    className={`absolute top-0.5 bottom-0.5 rounded bg-white/8 border ${active ? "border-primary/70" : "border-border/60"} px-1 overflow-hidden`}
                    style={{ left: pct(b.start), width: `calc(${pct(b.end)} - ${pct(b.start)})`, minWidth: 8 }}
                    title={b.text}
                  >
                    <span className="font-mono text-[9px] text-muted-foreground whitespace-nowrap">{b.text}</span>
                  </div>
                );
              })}
            </div>
          </div>

          {/* playhead */}
          {duration > 0 && (
            <div
              data-testid="timeline-playhead"
              className="absolute top-0 bottom-0 w-[2px] bg-[hsl(var(--playhead))] shadow-[0_0_0_1px_hsla(188,92%,45%,0.35)] pointer-events-none"
              style={{ left: pct(currentTime) }}
            >
              <div className="absolute -top-0.5 -left-[5px] w-3 h-3 rotate-45 bg-[hsl(var(--playhead))] rounded-[2px]" />
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
