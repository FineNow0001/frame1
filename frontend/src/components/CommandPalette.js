import { useMemo, useState } from "react";
import { Scissors, Repeat2, Captions, Images, Download, Film, AlignLeft, MapPin } from "lucide-react";
import { fmtTimeMs } from "@/lib/api";
import {
  CommandDialog, CommandEmpty, CommandGroup, CommandInput, CommandItem, CommandList, CommandSeparator,
} from "@/components/ui/command";

export default function CommandPalette({ open, setOpen, transcript, onSeek, actions }) {
  const [query, setQuery] = useState("");

  const transcriptMatches = useMemo(() => {
    if (!transcript || query.trim().length < 2) return [];
    const q = query.toLowerCase().trim();
    const words = transcript.words;
    const out = [];
    for (let i = 0; i < words.length && out.length < 6; i++) {
      const windowText = words.slice(i, i + Math.max(q.split(" ").length, 4)).map((w) => w.word).join(" ");
      if (windowText.toLowerCase().includes(q)) {
        out.push({ time: words[i].start, text: windowText });
        i += 3;
      }
    }
    return out;
  }, [transcript, query]);

  const runAndClose = (fn) => {
    setOpen(false);
    setQuery("");
    fn();
  };

  return (
    <CommandDialog open={open} onOpenChange={setOpen} data-testid="command-palette-dialog">
      <CommandInput
        data-testid="command-palette-input"
        placeholder="Search actions or transcript…"
        value={query}
        onValueChange={setQuery}
      />
      <CommandList className="frame-scrollbar">
        <CommandEmpty>No results.</CommandEmpty>
        <CommandGroup heading="Agents">
          <CommandItem data-testid="command-palette-item" onSelect={() => runAndClose(actions.runSilence)}>
            <Scissors className="w-4 h-4 mr-2 text-primary" /> Trim silences
          </CommandItem>
          <CommandItem data-testid="command-palette-item" onSelect={() => runAndClose(actions.runRetake)}>
            <Repeat2 className="w-4 h-4 mr-2 text-primary" /> Pick best take
          </CommandItem>
          <CommandItem data-testid="command-palette-item" onSelect={() => runAndClose(() => actions.enableCaptions("youtube"))}>
            <Captions className="w-4 h-4 mr-2 text-primary" /> Add captions (YouTube style)
          </CommandItem>
          <CommandItem data-testid="command-palette-item" onSelect={() => runAndClose(() => actions.enableCaptions("tiktok"))}>
            <Captions className="w-4 h-4 mr-2 text-primary" /> Add captions (TikTok style)
          </CommandItem>
          <CommandItem data-testid="command-palette-item" onSelect={() => runAndClose(actions.runBrollSuggest)}>
            <Images className="w-4 h-4 mr-2 text-primary" /> Suggest b-roll
          </CommandItem>
        </CommandGroup>
        <CommandSeparator />
        <CommandGroup heading="Project">
          <CommandItem data-testid="command-palette-item" onSelect={() => runAndClose(actions.openExport)}>
            <Download className="w-4 h-4 mr-2 text-primary" /> Export…
          </CommandItem>
          <CommandItem data-testid="command-palette-item" onSelect={() => runAndClose(() => actions.showPanel("media"))}>
            <Film className="w-4 h-4 mr-2 text-muted-foreground" /> Show media panel
          </CommandItem>
          <CommandItem data-testid="command-palette-item" onSelect={() => runAndClose(() => actions.showPanel("transcript"))}>
            <AlignLeft className="w-4 h-4 mr-2 text-muted-foreground" /> Show transcript
          </CommandItem>
        </CommandGroup>
        {transcriptMatches.length > 0 && (
          <>
            <CommandSeparator />
            <CommandGroup heading="Transcript matches">
              {transcriptMatches.map((m, i) => (
                <CommandItem key={i} data-testid="command-palette-transcript-match" onSelect={() => runAndClose(() => onSeek(m.time))}>
                  <MapPin className="w-4 h-4 mr-2 text-primary" />
                  <span className="font-mono text-xs text-primary mr-2">{fmtTimeMs(m.time)}</span>
                  <span className="truncate text-muted-foreground">{m.text}</span>
                </CommandItem>
              ))}
            </CommandGroup>
          </>
        )}
      </CommandList>
    </CommandDialog>
  );
}
