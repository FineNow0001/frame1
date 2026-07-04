import { useEffect, useMemo, useState } from "react";
import { toast } from "sonner";
import { Download, Loader2, Youtube, Smartphone, Mic, FileText } from "lucide-react";
import { api, downloadUrl } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Switch } from "@/components/ui/switch";
import { Progress } from "@/components/ui/progress";
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogDescription,
} from "@/components/ui/dialog";

const PRESETS = [
  { key: "youtube", label: "YouTube 16:9", desc: "H.264 MP4 · 1080p", icon: Youtube },
  { key: "vertical", label: "Vertical 9:16", desc: "Reels / TikTok / Shorts", icon: Smartphone },
  { key: "podcast", label: "Podcast MP3", desc: "Audio only, cuts applied", icon: Mic },
  { key: "srt", label: "Captions SRT", desc: "Subtitle file", icon: FileText },
  { key: "vtt", label: "Captions VTT", desc: "Web subtitle file", icon: FileText },
];

export default function ExportDialog({ open, setOpen, media, captionSettings, exports, jobs, onStarted }) {
  const [preset, setPreset] = useState("youtube");
  const [burnCaptions, setBurnCaptions] = useState(false);
  const [applyCuts, setApplyCuts] = useState(true);
  const [activeExportId, setActiveExportId] = useState(null);

  const activeExport = useMemo(
    () => exports.find((e) => e.id === activeExportId),
    [exports, activeExportId]
  );
  const activeJob = useMemo(
    () => jobs.find((j) => j.export_id === activeExportId || (j.type === "export" && j.status !== "completed")),
    [jobs, activeExportId]
  );

  useEffect(() => {
    if (!open) setActiveExportId(null);
  }, [open]);

  const start = async () => {
    if (!media) {
      toast.error("Upload a video first");
      return;
    }
    try {
      const res = await api.post(`/media/${media.id}/export`, {
        preset, burn_captions: burnCaptions, apply_cuts: applyCuts,
      });
      setActiveExportId(res.data.export_id);
      toast.info("Export started");
      onStarted();
    } catch (e) {
      toast.error(e.response?.data?.detail || "Export failed to start");
    }
  };

  const isVideo = preset === "youtube" || preset === "vertical";
  const processing = activeExport && activeExport.status === "processing";

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogContent data-testid="export-dialog" className="bg-[hsl(var(--surface-1))] max-w-md">
        <DialogHeader>
          <DialogTitle>Export</DialogTitle>
          <DialogDescription>
            {media ? `Rendering from “${media.filename}”` : "No media selected"}
          </DialogDescription>
        </DialogHeader>

        <div className="grid grid-cols-1 gap-2">
          {PRESETS.map((p) => (
            <button
              key={p.key}
              data-testid="export-preset-option"
              onClick={() => setPreset(p.key)}
              className={`flex items-center gap-3 text-left rounded-lg border p-2.5 transition-colors duration-150 ${
                preset === p.key ? "border-primary/60 bg-[hsla(188,92%,45%,0.08)]" : "border-border/60 bg-white/3 hover:bg-white/6"
              }`}
            >
              <p.icon className="w-4 h-4 text-primary shrink-0" />
              <div>
                <div className="text-xs font-medium">{p.label}</div>
                <div className="text-[11px] text-muted-foreground">{p.desc}</div>
              </div>
            </button>
          ))}
        </div>

        <div className="space-y-2.5">
          {isVideo && (
            <label className="flex items-center justify-between text-xs">
              <span>Burn in captions <span className="text-muted-foreground">({captionSettings.preset} style)</span></span>
              <Switch data-testid="export-burn-in-switch" checked={burnCaptions} onCheckedChange={setBurnCaptions} />
            </label>
          )}
          {(isVideo || preset === "podcast") && (
            <label className="flex items-center justify-between text-xs">
              <span>Apply cuts <span className="text-muted-foreground">(silences + retakes)</span></span>
              <Switch data-testid="export-apply-cuts-switch" checked={applyCuts} onCheckedChange={setApplyCuts} />
            </label>
          )}
        </div>

        {processing || (activeJob && !activeExport?.status?.match(/completed|failed/)) ? (
          <div className="space-y-2">
            <div className="flex items-center gap-2 text-xs text-primary">
              <Loader2 className="w-3.5 h-3.5 animate-spin" /> {activeJob?.message || "Rendering…"}
            </div>
            <Progress value={(activeJob?.progress || 0.1) * 100} className="h-1.5" />
          </div>
        ) : activeExport?.status === "completed" ? (
          <Button data-testid="export-download-button" asChild className="w-full gap-2">
            <a href={downloadUrl(activeExport.id)} download>
              <Download className="w-4 h-4" /> Download {activeExport.label}
            </a>
          </Button>
        ) : activeExport?.status === "failed" ? (
          <p className="text-xs text-destructive">Export failed — check that the video is transcribed if using captions.</p>
        ) : null}

        {!activeExport && (
          <Button data-testid="export-start-button" className="w-full gap-2" onClick={start} disabled={!media}>
            <Download className="w-4 h-4" /> Start export
          </Button>
        )}
      </DialogContent>
    </Dialog>
  );
}
