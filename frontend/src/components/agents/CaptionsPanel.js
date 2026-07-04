import { Captions, Download } from "lucide-react";
import { srtUrl, vttUrl } from "@/lib/api";
import { Switch } from "@/components/ui/switch";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";

const PRESETS = [
  { key: "youtube", label: "YouTube", desc: "Clean white on dark bar" },
  { key: "tiktok", label: "TikTok", desc: "Bold uppercase, word highlight" },
  { key: "documentary", label: "Documentary", desc: "Subtle, longer lines" },
  { key: "minimal", label: "Minimal", desc: "Small, no background" },
];

export default function CaptionsPanel({ media, settings, onUpdate, transcript }) {
  return (
    <div data-testid="captions-panel" className="flex flex-col h-full min-h-0">
      <div className="h-10 px-3 flex items-center justify-between border-b border-border/60 shrink-0">
        <span className="text-sm font-medium">Caption Agent</span>
      </div>
      <div className="p-3 space-y-4">
        <div className="flex items-center justify-between rounded-lg border border-border/60 bg-white/3 p-3">
          <div>
            <div className="text-xs font-medium">Show captions</div>
            <div className="text-[11px] text-muted-foreground">Live overlay on the preview player</div>
          </div>
          <Switch
            data-testid="captions-enable-switch"
            checked={settings.enabled}
            onCheckedChange={(v) => onUpdate({ ...settings, enabled: v })}
            disabled={!transcript}
          />
        </div>

        <div>
          <Label className="font-mono text-[10px] uppercase tracking-widest text-muted-foreground">Style preset</Label>
          <div className="grid grid-cols-1 gap-2 mt-2">
            {PRESETS.map((p) => (
              <button
                key={p.key}
                data-testid="captions-preset-tab"
                onClick={() => onUpdate({ ...settings, preset: p.key, enabled: true })}
                disabled={!transcript}
                className={`text-left rounded-lg border p-2.5 transition-colors duration-150 ${
                  settings.preset === p.key ? "border-primary/60 bg-[hsla(188,92%,45%,0.08)]" : "border-border/60 bg-white/3 hover:bg-white/6"
                } disabled:opacity-50`}
              >
                <div className="text-xs font-medium">{p.label}</div>
                <div className="text-[11px] text-muted-foreground">{p.desc}</div>
              </button>
            ))}
          </div>
        </div>

        {transcript && media && (
          <div className="space-y-2">
            <Label className="font-mono text-[10px] uppercase tracking-widest text-muted-foreground">Download</Label>
            <div className="flex gap-2">
              <Button data-testid="captions-download-srt" asChild variant="outline" size="sm" className="flex-1 gap-1.5">
                <a href={srtUrl(media.id, settings.preset)} download>
                  <Download className="w-3.5 h-3.5" /> SRT
                </a>
              </Button>
              <Button data-testid="captions-download-vtt" asChild variant="outline" size="sm" className="flex-1 gap-1.5">
                <a href={vttUrl(media.id, settings.preset)} download>
                  <Download className="w-3.5 h-3.5" /> VTT
                </a>
              </Button>
            </div>
            <p className="text-[11px] text-muted-foreground">Burn captions into the video from the Export dialog.</p>
          </div>
        )}

        {!transcript && (
          <div className="grid place-items-center py-6">
            <div className="text-center">
              <Captions className="w-8 h-8 text-muted-foreground/40 mx-auto mb-2" />
              <p className="text-xs text-muted-foreground">Captions unlock once your video is transcribed.</p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
