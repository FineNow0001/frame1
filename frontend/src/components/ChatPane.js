import { useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { Send, X, Sparkles, Loader2, MapPin } from "lucide-react";
import { api, fmtTimeMs } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";

const QUICK_PROMPTS = [
  "Trim the silences",
  "Add TikTok style captions",
  "Find my best takes",
  "Suggest b-roll",
  "Export a vertical version for Reels",
];

export default function ChatPane({ projectId, mediaId, onSeek, onClose }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const scrollRef = useRef(null);

  useEffect(() => {
    api.get(`/projects/${projectId}/chat`).then((res) => setMessages(res.data)).catch(() => {});
  }, [projectId]);

  useEffect(() => {
    const el = scrollRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages, sending]);

  const send = async (text) => {
    const msg = (text || input).trim();
    if (!msg || sending) return;
    setInput("");
    setSending(true);
    setMessages((m) => [...m, { id: `tmp-${Date.now()}`, role: "user", content: msg }]);
    try {
      const res = await api.post(`/projects/${projectId}/chat`, { message: msg, media_id: mediaId });
      setMessages((m) => [...m.filter((x) => !String(x.id).startsWith("tmp-")), res.data.user, res.data.assistant]);
    } catch (e) {
      toast.error("Chat failed — try again");
      setMessages((m) => m.filter((x) => !String(x.id).startsWith("tmp-")));
    } finally {
      setSending(false);
    }
  };

  return (
    <div data-testid="editor-chat-pane" className="w-[340px] shrink-0 border-l border-border/60 bg-[hsl(var(--surface-1))] flex flex-col min-h-0">
      <div className="h-10 px-3 flex items-center justify-between border-b border-border/60 shrink-0">
        <div className="flex items-center gap-1.5">
          <Sparkles className="w-3.5 h-3.5 text-primary" />
          <span className="text-sm font-medium">AI Copilot</span>
        </div>
        <button data-testid="editor-chat-close" className="text-muted-foreground hover:text-foreground" onClick={onClose}>
          <X className="w-4 h-4" />
        </button>
      </div>

      <div ref={scrollRef} className="flex-1 min-h-0 overflow-y-auto frame-scrollbar">
        <div className="p-3 space-y-3">
          {messages.length === 0 && (
            <div className="space-y-2">
              <p className="text-xs text-muted-foreground">Tell me what to do with your footage — I can run agents, search the transcript and export.</p>
              {QUICK_PROMPTS.map((q) => (
                <button
                  key={q}
                  data-testid="chat-quick-prompt"
                  onClick={() => send(q)}
                  className="block w-full text-left rounded-lg border border-border/60 bg-white/3 hover:bg-white/6 px-2.5 py-1.5 text-xs transition-colors duration-150"
                >
                  {q}
                </button>
              ))}
            </div>
          )}
          {messages.map((m) => (
            <div key={m.id} data-testid="editor-chat-message" className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              <div className={`max-w-[85%] rounded-lg px-3 py-2 text-xs leading-5 ${
                m.role === "user" ? "bg-[hsla(188,92%,45%,0.14)] text-foreground" : "bg-white/5 text-foreground"
              }`}>
                {m.content}
                {m.action?.matches?.length > 0 && (
                  <div className="mt-2 space-y-1">
                    {m.action.matches.map((match, i) => (
                      <button
                        key={i}
                        data-testid="chat-match-jump"
                        onClick={() => onSeek(match.time)}
                        className="flex items-center gap-1.5 w-full text-left rounded bg-white/5 hover:bg-white/10 px-2 py-1 font-mono text-[10px] text-primary transition-colors duration-100"
                      >
                        <MapPin className="w-3 h-3 shrink-0" /> {fmtTimeMs(match.time)}
                        <span className="text-muted-foreground truncate">{match.text}</span>
                      </button>
                    ))}
                  </div>
                )}
                {m.action?.job_id && (
                  <div className="mt-1.5 font-mono text-[10px] text-primary">agent started → watch the status bar</div>
                )}
              </div>
            </div>
          ))}
          {sending && (
            <div className="flex justify-start">
              <div className="rounded-lg bg-white/5 px-3 py-2">
                <Loader2 className="w-3.5 h-3.5 animate-spin text-primary" />
              </div>
            </div>
          )}
        </div>
      </div>

      <div className="p-3 border-t border-border/60 shrink-0">
        <div className="flex gap-2">
          <Textarea
            data-testid="editor-chat-input"
            placeholder='e.g. "trim silences" or "find welcome back"'
            className="min-h-[38px] max-h-24 text-xs resize-none"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                send();
              }
            }}
          />
          <Button data-testid="editor-chat-send-button" size="icon" className="h-[38px] w-[38px] shrink-0" onClick={() => send()} disabled={sending || !input.trim()}>
            <Send className="w-4 h-4" />
          </Button>
        </div>
        <p className="font-mono text-[10px] text-muted-foreground mt-1.5">Enter to send · Shift+Enter newline</p>
      </div>
    </div>
  );
}
