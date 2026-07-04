import { toast } from "sonner";
import { Repeat2, Loader2, Trophy } from "lucide-react";
import { api, fmtTimeMs } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";

function ScoreBar({ label, value }) {
  return (
    <div className="flex items-center gap-1.5">
      <span className="font-mono text-[9px] text-muted-foreground w-10">{label}</span>
      <div className="flex-1 h-1 rounded bg-white/8">
        <div className="h-full rounded bg-primary/70" style={{ width: `${Math.min(100, value * 10)}%` }} />
      </div>
      <span className="font-mono text-[9px] text-muted-foreground w-5 text-right">{value.toFixed(0)}</span>
    </div>
  );
}

export default function RetakePanel({ media, run, jobs, onRun, onChanged, onSeek }) {
  const running = jobs.some((j) => j.type === "retake");

  const useTake = async (groupId, takeIndex) => {
    await api.post(`/retake-runs/${run.id}/select`, { group_id: groupId, take_index: takeIndex, applied: true });
    toast.success("Best take selected — other takes will be cut on export");
    onChanged();
  };

  return (
    <div className="flex flex-col h-full min-h-0">
      <div className="h-10 px-3 flex items-center border-b border-border/60 shrink-0">
        <span className="text-sm font-medium">Retake Agent</span>
      </div>
      <div data-testid="retake-panel" className="p-3 shrink-0">
        <Button data-testid="retake-run-button" className="w-full gap-2" disabled={!media || running} onClick={onRun}>
          {running ? <Loader2 className="w-4 h-4 animate-spin" /> : <Repeat2 className="w-4 h-4" />}
          {running ? "Analyzing takes…" : run ? "Re-run Retake Agent" : "Run Retake Agent"}
        </Button>
      </div>
      {run && run.groups.length === 0 && (
        <p className="text-xs text-muted-foreground text-center px-6 py-4">No repeated takes found in this footage.</p>
      )}
      {run && run.groups.length > 0 && (
        <ScrollArea className="flex-1 min-h-0">
          <div className="px-3 pb-3 space-y-3">
            {run.groups.map((g) => (
              <div key={g.id} className="rounded-lg border border-border/60 bg-white/3 p-2.5">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-medium truncate">{g.topic}</span>
                  {g.applied && <Badge className="bg-[hsla(152,62%,42%,0.2)] text-[hsl(152,62%,55%)] border-0 text-[9px]">applied</Badge>}
                </div>
                <div className="space-y-2">
                  {g.takes.map((t, ti) => {
                    const isSelected = g.selected_index === ti;
                    const isBest = g.best_index === ti;
                    return (
                      <div
                        key={ti}
                        data-testid="retake-take-item"
                        className={`rounded-md border p-2 ${isSelected ? "border-primary/60 bg-[hsla(188,92%,45%,0.08)]" : "border-border/60"}`}
                      >
                        <div className="flex items-center gap-2 mb-1.5">
                          <button className="font-mono text-[10px] text-primary hover:underline" onClick={() => onSeek(t.start)}>
                            {fmtTimeMs(t.start)}
                          </button>
                          {isBest && (
                            <Badge variant="outline" className="gap-1 px-1.5 py-0 text-[9px] font-mono border-[hsla(43,96%,56%,0.5)] text-[hsl(43,96%,60%)]">
                              <Trophy className="w-2.5 h-2.5" /> AI pick
                            </Badge>
                          )}
                          <span className="ml-auto font-mono text-[10px] text-muted-foreground">{t.overall.toFixed(1)}/10</span>
                        </div>
                        <p className="text-[11px] text-muted-foreground leading-4 mb-1.5 line-clamp-2">“{t.text}”</p>
                        <div className="space-y-0.5 mb-1.5">
                          <ScoreBar label="clarity" value={t.clarity} />
                          <ScoreBar label="energy" value={t.energy} />
                          <ScoreBar label="pacing" value={t.pacing} />
                        </div>
                        {!isSelected || !g.applied ? (
                          <Button data-testid="retake-use-take-button" size="sm" variant={isSelected ? "default" : "outline"}
                            className="w-full h-7 text-xs" onClick={() => useTake(g.id, ti)}>
                            Use this take
                          </Button>
                        ) : (
                          <div className="text-center font-mono text-[10px] text-primary py-1">selected — others cut on export</div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>
        </ScrollArea>
      )}
      {!run && !running && (
        <div className="flex-1 grid place-items-center p-6">
          <p className="text-xs text-muted-foreground text-center">
            Finds repeated takes of the same line, scores them on clarity / energy / pacing and suggests the best one.
          </p>
        </div>
      )}
    </div>
  );
}
