import { useRef, useState } from "react";
import { toast } from "sonner";
import { Images, Loader2, Upload, MapPin, Check } from "lucide-react";
import { api, thumbUrl, fmtTimeMs } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";

export default function BRollPanel({ projectId, media, brollMedia, run, jobs, onRun, onChanged, onPlaced, onSeek }) {
  const inputRef = useRef(null);
  const [uploading, setUploading] = useState(false);
  const running = jobs.some((j) => j.type === "broll_suggest");
  const tagging = jobs.some((j) => j.type === "broll_tag");

  const upload = async (file) => {
    if (!file) return;
    const form = new FormData();
    form.append("file", file);
    setUploading(true);
    try {
      await api.post(`/projects/${projectId}/upload?kind=broll`, form, { headers: { "Content-Type": "multipart/form-data" } });
      toast.success("B-roll uploaded — AI tagging started");
      onChanged();
    } catch (e) {
      toast.error(e.response?.data?.detail || "Upload failed");
    } finally {
      setUploading(false);
      if (inputRef.current) inputRef.current.value = "";
    }
  };

  const place = async (idx) => {
    await api.post(`/broll-runs/${run.id}/place`, { suggestion_idx: idx });
    toast.success("B-roll placed on timeline");
    onPlaced();
  };

  return (
    <div data-testid="broll-panel" className="flex flex-col h-full min-h-0">
      <div className="h-10 px-3 flex items-center justify-between border-b border-border/60 shrink-0">
        <span className="text-sm font-medium">B-Roll Agent</span>
        {tagging && <Loader2 className="w-3.5 h-3.5 animate-spin text-primary" />}
      </div>
      <div className="p-3 space-y-2 shrink-0">
        <input ref={inputRef} type="file" accept="video/*" className="hidden" onChange={(e) => upload(e.target.files?.[0])} />
        <Button data-testid="broll-upload-button" variant="outline" size="sm" className="w-full gap-2" onClick={() => inputRef.current?.click()} disabled={uploading}>
          {uploading ? <Loader2 className="w-4 h-4 animate-spin" /> : <Upload className="w-4 h-4" />}
          {uploading ? "Uploading…" : "Add b-roll clip"}
        </Button>
        <Button data-testid="broll-suggest-button" className="w-full gap-2" disabled={!media || running || brollMedia.length === 0} onClick={onRun}>
          {running ? <Loader2 className="w-4 h-4 animate-spin" /> : <Images className="w-4 h-4" />}
          {running ? "Matching b-roll…" : "Suggest placements"}
        </Button>
      </div>
      <ScrollArea className="flex-1 min-h-0">
        <div className="px-3 pb-3 space-y-4">
          <div className="space-y-2">
            <div className="font-mono text-[10px] uppercase tracking-widest text-muted-foreground">Library ({brollMedia.length})</div>
            {brollMedia.length === 0 && <p className="text-xs text-muted-foreground">Upload clips — the AI tags them at import so it can match them to what you say.</p>}
            {brollMedia.map((b) => (
              <div key={b.id} data-testid="broll-clip-card" className="flex gap-2.5 rounded-lg border border-border/60 bg-white/3 p-2">
                <div className="w-16 aspect-video rounded bg-black overflow-hidden shrink-0">
                  {b.thumbnail && <img src={thumbUrl(b.id)} alt="" className="w-full h-full object-cover" />}
                </div>
                <div className="min-w-0">
                  <div className="text-[11px] font-medium truncate">{b.filename}</div>
                  <div className="flex flex-wrap gap-1 mt-1">
                    {(b.tags || []).slice(0, 4).map((t) => (
                      <Badge key={t} variant="outline" className="px-1 py-0 text-[9px] font-mono border-border/60 text-muted-foreground">{t}</Badge>
                    ))}
                    {b.status === "processing" && <span className="font-mono text-[9px] text-primary animate-pulse">tagging…</span>}
                  </div>
                </div>
              </div>
            ))}
          </div>

          {run && (
            <div className="space-y-2">
              <div className="font-mono text-[10px] uppercase tracking-widest text-muted-foreground">Suggestions ({run.suggestions.length})</div>
              {run.suggestions.length === 0 && <p className="text-xs text-muted-foreground">No strong matches found between the transcript and your library.</p>}
              {run.suggestions.map((s) => {
                const clip = brollMedia.find((b) => b.id === s.media_id);
                return (
                  <div key={s.idx} data-testid="broll-suggestion-item" className="rounded-lg border border-border/60 bg-white/3 p-2.5">
                    <div className="flex items-center gap-2 mb-1">
                      <button className="font-mono text-[10px] text-primary hover:underline flex items-center gap-1" onClick={() => onSeek(s.start)}>
                        <MapPin className="w-3 h-3" /> {fmtTimeMs(s.start)}
                      </button>
                      <span className="font-mono text-[10px] text-muted-foreground ml-auto">{Math.round(s.score * 100)}% match</span>
                    </div>
                    <div className="text-[11px] font-medium truncate mb-0.5">{clip?.filename || "clip"}</div>
                    <p className="text-[11px] text-muted-foreground leading-4 mb-2">{s.reason}</p>
                    {s.placed ? (
                      <div className="flex items-center gap-1.5 font-mono text-[10px] text-[hsl(152,62%,55%)]"><Check className="w-3 h-3" /> placed on timeline</div>
                    ) : (
                      <Button data-testid="broll-place-button" size="sm" variant="outline" className="w-full h-7 text-xs" onClick={() => place(s.idx)}>
                        Place on timeline
                      </Button>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </ScrollArea>
    </div>
  );
}
