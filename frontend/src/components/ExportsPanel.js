import { Download, PackageOpen, Loader2, XCircle } from "lucide-react";
import { downloadUrl } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";

export default function ExportsPanel({ exports, onOpenExport }) {
  return (
    <div className="flex flex-col h-full min-h-0">
      <div className="h-10 px-3 flex items-center justify-between border-b border-border/60 shrink-0">
        <span className="text-sm font-medium">Exports</span>
        <Button data-testid="exports-new-button" size="sm" variant="outline" className="h-7 text-xs" onClick={onOpenExport}>New export</Button>
      </div>
      {exports.length === 0 ? (
        <div className="flex-1 grid place-items-center p-6">
          <div className="text-center">
            <PackageOpen className="w-8 h-8 text-muted-foreground/40 mx-auto mb-3" />
            <p className="text-xs text-muted-foreground">No exports yet. Render YouTube, vertical, podcast or caption files.</p>
          </div>
        </div>
      ) : (
        <ScrollArea className="flex-1 min-h-0">
          <div className="p-3 space-y-2">
            {exports.map((e) => (
              <div key={e.id} data-testid="export-history-row" className="rounded-lg border border-border/60 bg-white/3 p-2.5">
                <div className="flex items-center gap-2">
                  <span className="text-xs font-medium">{e.label}</span>
                  {e.status === "processing" && <Loader2 className="w-3 h-3 animate-spin text-primary" />}
                  {e.status === "failed" && <XCircle className="w-3 h-3 text-destructive" />}
                  {e.burn_captions && <Badge variant="outline" className="px-1 py-0 text-[9px] font-mono">CC</Badge>}
                  {e.apply_cuts && <Badge variant="outline" className="px-1 py-0 text-[9px] font-mono">cuts</Badge>}
                </div>
                <div className="flex items-center justify-between mt-1.5">
                  <span className="font-mono text-[10px] text-muted-foreground">
                    {e.size ? `${(e.size / 1024 / 1024).toFixed(1)} MB` : e.status}
                  </span>
                  {e.status === "completed" && (
                    <Button data-testid="export-history-download" asChild size="sm" variant="ghost" className="h-6 gap-1 text-xs text-primary">
                      <a href={downloadUrl(e.id)} download><Download className="w-3 h-3" /> Download</a>
                    </Button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </ScrollArea>
      )}
    </div>
  );
}
