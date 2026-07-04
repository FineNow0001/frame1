import { useState } from "react";
import { toast } from "sonner";
import { Scissors, Loader2, Undo2, Check, Eye } from "lucide-react";
import { api, fmtTimeMs } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

const LABEL_STYLE = {
  remove: "border-l-[hsl(var(--remove))]",
  keep: "border-l-[hsl(var(--keep))]",
  uncertain: "border-l-[hsl(var(--uncertain))]",
};
const BADGE_STYLE = {
  remove: "bg-[hsla(0,72%,51%,0.15)] text-[hsl(0,72%,65%)] border-[hsla(0,72%,51%,0.4)]",
  keep: "bg-[hsla(152,62%,42%,0.15)] text-[hsl(152,62%,55%)] border-[hsla(152,62%,42%,0.4)]",
  uncertain: "bg-[hsla(43,96%,56%,0.15)] text-[hsl(43,96%,60%)] border-[hsla(43,96%,56%,0.4)]",
};

export default function SilencePanel({ media, run, jobs, onRun, onChanged, previewCuts, setPreviewCuts, onSeek }) {
  const [minDur, setMinDur] = useState("0.8");
  const [noiseDb, setNoiseDb] = useState("-35");
  const running = jobs.some((j) => j.type === "silence");

  const toggleInterval = async (idx, approved) => {
    await api.put(`/silence-runs/${run.id}/intervals/${idx}`, { approved });
    onChanged();
  };

  const apply = async () => {
    await api.post(`/silence-runs/${run.id}/apply`);
    toast.success("Cuts applied — exports will skip removed silences");
    onChanged();
  };
  const undo = async () => {
    await api.post(`/silence-runs/${run.id}/undo`);
    toast.info("Cuts reverted");
    onChanged();
  };

  const savings = run ? run.intervals.filter((i) => i.approved).reduce((a, i) => a + i.duration, 0) : 0;

  return (
    <div className="flex flex-col h-full min-h-0">
      <div className="h-10 px-3 flex items-center justify-between border-b border-border/60 shrink-0">
        <span className="text-sm font-medium">Silence Agent</span>
        {run?.applied && <Badge className="bg-[hsla(152,62%,42%,0.2)] text-[hsl(152,62%,55%)] border-0 text-[10px]">applied</Badge>}
      </div>
      <div data-testid="silence-review-panel" className="p-3 space-y-3 shrink-0">
        <div className="grid grid-cols-2 gap-2">
          <div>
            <Label className="font-mono text-[10px] text-muted-foreground">Min silence (s)</Label>
            <Input data-testid="silence-min-duration-input" value={minDur} onChange={(e) => setMinDur(e.target.value)} className="h-8 text-xs mt-1" />
          </div>
          <div>
            <Label className="font-mono text-[10px] text-muted-foreground">dB floor</Label>
            <Input data-testid="silence-noise-db-input" value={noiseDb} onChange={(e) => setNoiseDb(e.target.value)} className="h-8 text-xs mt-1" />
          </div>
        </div>
        <Button
          data-testid="silence-run-button"
          className="w-full gap-2"
          disabled={!media || running}
          onClick={() => onRun({ min_duration: parseFloat(minDur) || 0.8, noise_db: parseFloat(noiseDb) || -35 })}
        >
          {running ? <Loader2 className="w-4 h-4 animate-spin" /> : <Scissors className="w-4 h-4" />}
          {running ? "Detecting silences…" : run ? "Re-run Silence Agent" : "Run Silence Agent"}
        </Button>
      </div>

      {run && (
        <>
          <div className="px-3 pb-2 flex items-center justify-between shrink-0">
            <span className="font-mono text-[11px] text-muted-foreground">
              {run.intervals.length} pauses · saves {savings.toFixed(1)}s
            </span>
            <label className="flex items-center gap-1.5 font-mono text-[11px] text-muted-foreground cursor-pointer">
              <Eye className="w-3 h-3" /> preview
              <Switch data-testid="silence-preview-toggle" checked={previewCuts} onCheckedChange={setPreviewCuts} className="scale-75" />
            </label>
          </div>
          <ScrollArea className="flex-1 min-h-0">
            <div className="px-3 space-y-1.5 pb-2">
              {run.intervals.map((iv, i) => (
                <div
                  key={i}
                  data-testid="silence-review-row"
                  className={`rounded-lg border border-border/60 border-l-2 ${LABEL_STYLE[iv.label]} bg-white/3 p-2`}
                >
                  <div className="flex items-center gap-2">
                    <button className="font-mono text-[11px] text-primary hover:underline" onClick={() => onSeek(iv.start)}>
                      {fmtTimeMs(iv.start)}
                    </button>
                    <span className="font-mono text-[11px] text-muted-foreground">{iv.duration.toFixed(1)}s</span>
                    <Badge variant="outline" className={`px-1.5 py-0 text-[9px] font-mono ${BADGE_STYLE[iv.label]}`}>
                      {iv.label} {Math.round(iv.confidence * 100)}%
                    </Badge>
                    <div className="ml-auto flex items-center gap-1">
                      <span className="font-mono text-[9px] text-muted-foreground">cut</span>
                      <Switch
                        data-testid="silence-review-approve-toggle"
                        checked={iv.approved}
                        onCheckedChange={(v) => toggleInterval(i, v)}
                        className="scale-75"
                        disabled={run.applied}
                      />
                    </div>
                  </div>
                  {iv.reason && <p className="text-[11px] text-muted-foreground mt-1 leading-4">{iv.reason}</p>}
                </div>
              ))}
            </div>
          </ScrollArea>
          <div className="p-3 border-t border-border/60 flex gap-2 shrink-0">
            {!run.applied ? (
              <Button data-testid="silence-review-apply-cuts-button" className="flex-1 gap-2" onClick={apply}>
                <Check className="w-4 h-4" /> Apply cuts
              </Button>
            ) : (
              <Button data-testid="silence-review-undo-button" variant="secondary" className="flex-1 gap-2" onClick={undo}>
                <Undo2 className="w-4 h-4" /> Undo cuts
              </Button>
            )}
          </div>
        </>
      )}
      {!run && !running && (
        <div className="flex-1 grid place-items-center p-6">
          <p className="text-xs text-muted-foreground text-center">
            Detects dead air with FFmpeg, then classifies each pause with AI:
            <span className="text-[hsl(152,62%,55%)]"> keep</span>,
            <span className="text-[hsl(43,96%,60%)]"> uncertain</span> or
            <span className="text-[hsl(0,72%,65%)]"> remove</span>.
          </p>
        </div>
      )}
    </div>
  );
}
