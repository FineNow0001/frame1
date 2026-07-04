import { useRef, useState } from "react";
import { toast } from "sonner";
import { Film, Upload, Loader2, Trash2, Sparkles, CheckCircle2 } from "lucide-react";
import { api, thumbUrl, fmtTime } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";

function UploadButton({ projectId, kind, onChanged, label, testId }) {
  const inputRef = useRef(null);
  const [progress, setProgress] = useState(null);

  const upload = async (file) => {
    if (!file) return;
    const form = new FormData();
    form.append("file", file);
    setProgress(0);
    try {
      await api.post(`/projects/${projectId}/upload?kind=${kind}`, form, {
        headers: { "Content-Type": "multipart/form-data" },
        onUploadProgress: (e) => setProgress(Math.round((e.loaded / (e.total || 1)) * 100)),
      });
      toast.success(`${kind === "main" ? "Video" : "B-roll"} uploaded — processing started`);
      onChanged();
    } catch (e) {
      toast.error(e.response?.data?.detail || "Upload failed");
    } finally {
      setProgress(null);
      if (inputRef.current) inputRef.current.value = "";
    }
  };

  return (
    <div>
      <input ref={inputRef} type="file" accept="video/*,.mp4,.mov,.mkv,.webm" className="hidden"
        onChange={(e) => upload(e.target.files?.[0])} data-testid={`${testId}-input`} />
      <Button data-testid={testId} variant="outline" size="sm" className="w-full gap-2"
        onClick={() => inputRef.current?.click()} disabled={progress !== null}>
        {progress !== null ? <Loader2 className="w-4 h-4 animate-spin" /> : <Upload className="w-4 h-4" />}
        {progress !== null ? `Uploading ${progress}%` : label}
      </Button>
      {progress !== null && <Progress data-testid="upload-progress" value={progress} className="h-1 mt-2" />}
    </div>
  );
}

export default function MediaPanel({ projectId, mainMedia, brollMedia, activeMediaId, onSelect, onChanged, jobs }) {
  const [genLoading, setGenLoading] = useState(false);
  const sampleRunning = jobs.some((j) => j.type === "sample");

  const generateDemo = async () => {
    setGenLoading(true);
    try {
      await api.post(`/projects/${projectId}/sample`);
      toast.info("Generating demo footage — ~30s");
    } catch {
      toast.error("Could not start demo generation");
    } finally {
      setGenLoading(false);
    }
  };

  const removeMedia = async (e, mid) => {
    e.stopPropagation();
    await api.delete(`/media/${mid}`);
    toast.success("Removed");
    onChanged();
  };

  const MediaRow = ({ m, selectable }) => (
    <div
      data-testid="media-row"
      onClick={() => selectable && onSelect(m.id)}
      className={`group flex items-center gap-2.5 p-2 rounded-lg border transition-colors duration-150 ${
        selectable ? "cursor-pointer" : ""
      } ${m.id === activeMediaId ? "border-primary/60 bg-[hsla(188,92%,45%,0.08)]" : "border-border/60 bg-white/3 hover:bg-white/6"}`}
    >
      <div className="w-16 aspect-video rounded bg-black overflow-hidden shrink-0 grid place-items-center">
        {m.thumbnail ? <img src={thumbUrl(m.id)} alt="" className="w-full h-full object-cover" /> : <Film className="w-4 h-4 text-muted-foreground" />}
      </div>
      <div className="min-w-0 flex-1">
        <div className="text-xs font-medium truncate">{m.filename}</div>
        <div className="font-mono text-[10px] text-muted-foreground mt-0.5">
          {fmtTime(m.duration)} · {m.width}x{m.height}
        </div>
        {m.kind === "broll" && m.tags?.length > 0 && (
          <div className="flex flex-wrap gap-1 mt-1">
            {m.tags.slice(0, 3).map((t) => (
              <Badge key={t} variant="outline" className="px-1 py-0 text-[9px] font-mono border-border/60 text-muted-foreground">{t}</Badge>
            ))}
          </div>
        )}
      </div>
      {m.transcribed && m.kind === "main" && <CheckCircle2 className="w-3.5 h-3.5 text-[hsl(var(--keep))] shrink-0" />}
      <button data-testid="media-delete-button" onClick={(e) => removeMedia(e, m.id)}
        className="opacity-0 group-hover:opacity-100 text-muted-foreground hover:text-destructive shrink-0">
        <Trash2 className="w-3.5 h-3.5" />
      </button>
    </div>
  );

  return (
    <div className="flex flex-col h-full min-h-0">
      <div className="h-10 px-3 flex items-center border-b border-border/60 shrink-0">
        <span className="text-sm font-medium">Media</span>
      </div>
      <ScrollArea className="flex-1 min-h-0">
        <div className="p-3 space-y-4">
          <div className="space-y-2">
            <div className="font-mono text-[10px] uppercase tracking-widest text-muted-foreground">Raw takes</div>
            <UploadButton projectId={projectId} kind="main" onChanged={onChanged} label="Upload video" testId="upload-main-button" />
            <Button data-testid="media-generate-demo-button" variant="ghost" size="sm" className="w-full gap-2 text-primary"
              onClick={generateDemo} disabled={genLoading || sampleRunning}>
              {sampleRunning ? <Loader2 className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4" />}
              {sampleRunning ? "Generating demo…" : "Generate demo footage"}
            </Button>
            {mainMedia.length === 0 && <p className="text-xs text-muted-foreground px-1">No raw footage yet.</p>}
            {mainMedia.map((m) => <MediaRow key={m.id} m={m} selectable />)}
          </div>
          <div className="space-y-2">
            <div className="font-mono text-[10px] uppercase tracking-widest text-muted-foreground">B-roll library</div>
            <UploadButton projectId={projectId} kind="broll" onChanged={onChanged} label="Upload b-roll" testId="upload-broll-button" />
            {brollMedia.length === 0 && <p className="text-xs text-muted-foreground px-1">No b-roll clips yet.</p>}
            {brollMedia.map((m) => <MediaRow key={m.id} m={m} selectable={false} />)}
          </div>
        </div>
      </ScrollArea>
    </div>
  );
}
