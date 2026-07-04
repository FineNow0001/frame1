import { Film, AlignLeft, Scissors, Repeat2, Captions, Images, Download } from "lucide-react";
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip";

const ITEMS = [
  { key: "media", icon: Film, label: "Media", testId: "activity-rail-media" },
  { key: "transcript", icon: AlignLeft, label: "Transcript", testId: "activity-rail-transcript" },
  { key: "silence", icon: Scissors, label: "Silence Agent", testId: "activity-rail-silence" },
  { key: "retake", icon: Repeat2, label: "Retake Agent", testId: "activity-rail-retake" },
  { key: "captions", icon: Captions, label: "Captions", testId: "activity-rail-captions" },
  { key: "broll", icon: Images, label: "B-Roll", testId: "activity-rail-broll" },
  { key: "exports", icon: Download, label: "Exports", testId: "activity-rail-exports" },
];

export default function ActivityBar({ active, onChange }) {
  return (
    <div data-testid="editor-activity-rail" className="w-14 border-r border-border/60 bg-[hsl(var(--surface-2))] flex flex-col items-center py-2 gap-1 shrink-0">
      <TooltipProvider delayDuration={200}>
        {ITEMS.map(({ key, icon: Icon, label, testId }) => (
          <Tooltip key={key}>
            <TooltipTrigger asChild>
              <button
                data-testid={testId}
                onClick={() => onChange(key)}
                className={`w-10 h-10 rounded-lg grid place-items-center transition-colors duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[hsl(var(--ring))] ${
                  active === key
                    ? "bg-white/10 text-primary shadow-[0_0_0_1px_hsla(188,92%,45%,0.35)]"
                    : "text-muted-foreground hover:text-foreground hover:bg-white/5"
                }`}
              >
                <Icon className="w-[18px] h-[18px]" />
              </button>
            </TooltipTrigger>
            <TooltipContent side="right" className="font-mono text-xs">{label}</TooltipContent>
          </Tooltip>
        ))}
      </TooltipProvider>
    </div>
  );
}
