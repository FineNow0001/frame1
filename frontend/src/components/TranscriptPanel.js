import { useMemo, useState } from "react";
import { Search, AlignLeft } from "lucide-react";
import { Input } from "@/components/ui/input";
import { ScrollArea } from "@/components/ui/scroll-area";
import { fmtTime } from "@/lib/api";

export default function TranscriptPanel({ transcript, currentTime, onSeek, media }) {
  const [query, setQuery] = useState("");

  const matchIndexes = useMemo(() => {
    if (!transcript || !query.trim()) return new Set();
    const q = query.toLowerCase();
    const set = new Set();
    transcript.words.forEach((w, i) => {
      if (w.word.toLowerCase().includes(q)) set.add(i);
    });
    return set;
  }, [transcript, query]);

  return (
    <div className="flex flex-col h-full min-h-0">
      <div className="h-10 px-3 flex items-center justify-between border-b border-border/60 shrink-0">
        <span className="text-sm font-medium">Transcript</span>
        {transcript && <span className="font-mono text-[10px] text-muted-foreground">{transcript.words.length} words · {transcript.language}</span>}
      </div>
      <div className="p-3 pb-0 shrink-0">
        <div className="relative">
          <Search className="w-3.5 h-3.5 absolute left-2.5 top-1/2 -translate-y-1/2 text-muted-foreground" />
          <Input
            data-testid="transcript-search-input"
            placeholder="Search transcript…"
            className="pl-8 h-8 text-xs"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>
      </div>
      {!transcript ? (
        <div className="flex-1 grid place-items-center p-6">
          <div className="text-center">
            <AlignLeft className="w-8 h-8 text-muted-foreground/40 mx-auto mb-3" />
            <p className="text-xs text-muted-foreground">
              {media ? "Transcript will appear here after transcription completes." : "Upload a video to get a transcript."}
            </p>
          </div>
        </div>
      ) : (
        <ScrollArea className="flex-1 min-h-0">
          <div data-testid="transcript-chip-container" className="p-3 leading-7">
            {transcript.words.map((w, i) => {
              const active = currentTime >= w.start && currentTime <= w.end + 0.05;
              const matched = matchIndexes.has(i);
              return (
                <button
                  key={i}
                  data-testid="transcript-word-chip"
                  onClick={() => onSeek(w.start)}
                  title={fmtTime(w.start)}
                  className={`rounded-md px-1 py-0.5 text-xs transition-colors duration-100 hover:bg-white/10 ${
                    active ? "bg-[hsla(188,92%,45%,0.2)] text-primary outline outline-1 outline-[hsla(188,92%,45%,0.35)]" :
                    matched ? "bg-[hsla(43,96%,56%,0.25)]" : ""
                  }`}
                >
                  {w.word}
                </button>
              );
            })}
          </div>
        </ScrollArea>
      )}
    </div>
  );
}
