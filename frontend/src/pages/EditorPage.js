import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { ArrowLeft, Command, Download, MessageSquare, Loader2 } from "lucide-react";
import { api, fmtTime } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import ActivityBar from "@/components/ActivityBar";
import MediaPanel from "@/components/MediaPanel";
import TranscriptPanel from "@/components/TranscriptPanel";
import SilencePanel from "@/components/agents/SilencePanel";
import RetakePanel from "@/components/agents/RetakePanel";
import CaptionsPanel from "@/components/agents/CaptionsPanel";
import BRollPanel from "@/components/agents/BRollPanel";
import ExportsPanel from "@/components/ExportsPanel";
import VideoStage from "@/components/VideoStage";
import Timeline from "@/components/Timeline";
import ChatPane from "@/components/ChatPane";
import CommandPalette from "@/components/CommandPalette";
import ExportDialog from "@/components/ExportDialog";

const JOB_LABELS = {
  sample: "Demo footage",
  transcribe: "Transcribing",
  silence: "Silence Agent",
  retake: "Retake Agent",
  broll_tag: "B-Roll tagging",
  broll_suggest: "B-Roll Agent",
  export: "Exporting",
};

export default function EditorPage() {
  const { id } = useParams();
  const navigate = useNavigate();

  const [project, setProject] = useState(null);
  const [activeMediaId, setActiveMediaId] = useState(null);
  const [transcript, setTranscript] = useState(null);
  const [silenceRun, setSilenceRun] = useState(null);
  const [retakeRun, setRetakeRun] = useState(null);
  const [brollRun, setBrollRun] = useState(null);
  const [timeline, setTimeline] = useState({ placements: [] });
  const [captionSettings, setCaptionSettings] = useState({ enabled: false, preset: "youtube" });
  const [captionBlocks, setCaptionBlocks] = useState([]);
  const [exports, setExports] = useState([]);
  const [peaks, setPeaks] = useState([]);
  const [jobs, setJobs] = useState([]);

  const [activePanel, setActivePanel] = useState("media");
  const [chatOpen, setChatOpen] = useState(true);
  const [cmdOpen, setCmdOpen] = useState(false);
  const [exportOpen, setExportOpen] = useState(false);
  const [previewCuts, setPreviewCuts] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);

  const videoRef = useRef(null);
  const knownJobs = useRef(null);

  const mainMedia = useMemo(() => {
    if (!project) return [];
    return project.media.filter((m) => m.kind === "main");
  }, [project]);

  const brollMedia = useMemo(() => {
    if (!project) return [];
    return project.media.filter((m) => m.kind === "broll");
  }, [project]);

  const activeMedia = useMemo(
    () => mainMedia.find((m) => m.id === activeMediaId) || null,
    [mainMedia, activeMediaId]
  );

  // ---------------- data fetchers
  const fetchProject = useCallback(async () => {
    try {
      const res = await api.get(`/projects/${id}`);
      setProject(res.data);
      const mains = res.data.media.filter((m) => m.kind === "main");
      setActiveMediaId((prev) => (prev && mains.some((m) => m.id === prev) ? prev : mains.length ? mains[mains.length - 1].id : null));
    } catch {
      toast.error("Project not found");
      navigate("/");
    }
  }, [id, navigate]);

  const safeGet = async (url, setter) => {
    try {
      const res = await api.get(url);
      setter(res.data);
    } catch {
      /* 404 = not yet */
    }
  };

  const fetchTranscript = useCallback((mid) => safeGet(`/media/${mid}/transcript`, setTranscript), []);
  const fetchSilence = useCallback((mid) => safeGet(`/media/${mid}/silence`, setSilenceRun), []);
  const fetchRetakes = useCallback((mid) => safeGet(`/media/${mid}/retakes`, setRetakeRun), []);
  const fetchBroll = useCallback((mid) => safeGet(`/media/${mid}/broll-suggestions`, setBrollRun), []);
  const fetchTimeline = useCallback((mid) => safeGet(`/media/${mid}/timeline`, setTimeline), []);
  const fetchPeaks = useCallback((mid) => safeGet(`/media/${mid}/waveform`, (d) => setPeaks(d.peaks || [])), []);
  const fetchCaptions = useCallback(() => safeGet(`/projects/${id}/captions`, setCaptionSettings), [id]);
  const fetchExports = useCallback(() => safeGet(`/projects/${id}/exports`, setExports), [id]);

  useEffect(() => {
    fetchProject();
    fetchCaptions();
    fetchExports();
  }, [fetchProject, fetchCaptions, fetchExports]);

  useEffect(() => {
    if (!activeMediaId) return;
    setTranscript(null);
    setSilenceRun(null);
    setRetakeRun(null);
    setBrollRun(null);
    setPeaks([]);
    setTimeline({ placements: [] });
    fetchTranscript(activeMediaId);
    fetchSilence(activeMediaId);
    fetchRetakes(activeMediaId);
    fetchBroll(activeMediaId);
    fetchTimeline(activeMediaId);
    fetchPeaks(activeMediaId);
  }, [activeMediaId, fetchTranscript, fetchSilence, fetchRetakes, fetchBroll, fetchTimeline, fetchPeaks]);

  // caption blocks when transcript/preset ready
  useEffect(() => {
    if (!activeMediaId || !transcript) {
      setCaptionBlocks([]);
      return;
    }
    api.get(`/media/${activeMediaId}/captions/blocks?preset=${captionSettings.preset}`)
      .then((res) => setCaptionBlocks(res.data.blocks))
      .catch(() => setCaptionBlocks([]));
  }, [activeMediaId, transcript, captionSettings.preset]);

  // ---------------- job polling
  useEffect(() => {
    let stop = false;
    const poll = async () => {
      try {
        const res = await api.get(`/projects/${id}/jobs`);
        if (stop) return;
        const all = res.data;
        setJobs(all.filter((j) => j.status === "queued" || j.status === "running"));
        if (knownJobs.current === null) {
          knownJobs.current = Object.fromEntries(all.map((j) => [j.id, j.status]));
          return;
        }
        for (const j of all) {
          const prev = knownJobs.current[j.id];
          const wasActive = prev === "queued" || prev === "running" || prev === undefined;
          if (wasActive && j.status === "completed") {
            onJobDone(j);
          } else if (wasActive && j.status === "failed" && prev !== undefined) {
            toast.error(`${JOB_LABELS[j.type] || j.type} failed`, { description: j.message?.slice(0, 140) });
            if (j.type === "export") fetchExports();
          }
          knownJobs.current[j.id] = j.status;
        }
      } catch {
        /* network blip */
      }
    };
    poll();
    const iv = setInterval(poll, 2500);
    return () => { stop = true; clearInterval(iv); };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id, activeMediaId]);

  const onJobDone = (j) => {
    const mid = j.media_id || activeMediaId;
    switch (j.type) {
      case "sample":
        toast.success("Demo footage generated — transcription started");
        fetchProject();
        break;
      case "transcribe":
        toast.success(`Transcription complete (${j.result?.words || 0} words)`);
        fetchProject();
        if (mid) { fetchTranscript(mid); fetchPeaks(mid); }
        break;
      case "silence":
        toast.success(`Silence Agent found ${j.result?.intervals || 0} pauses`);
        if (mid) fetchSilence(mid);
        setActivePanel("silence");
        break;
      case "retake":
        toast.success(`Retake Agent found ${j.result?.groups || 0} retake group(s)`);
        if (mid) fetchRetakes(mid);
        setActivePanel("retake");
        break;
      case "broll_tag":
        toast.success("B-roll tagged");
        fetchProject();
        break;
      case "broll_suggest":
        toast.success(`B-Roll Agent made ${j.result?.suggestions || 0} suggestion(s)`);
        if (mid) fetchBroll(mid);
        setActivePanel("broll");
        break;
      case "export":
        toast.success("Export ready for download");
        fetchExports();
        break;
      default:
        break;
    }
  };

  // ---------------- playback time loop + preview-cut skipping
  useEffect(() => {
    let raf;
    let last = 0;
    const loop = (ts) => {
      const v = videoRef.current;
      if (v && ts - last > 66) {
        last = ts;
        const t = v.currentTime;
        setCurrentTime(t);
        if (previewCuts && silenceRun && !v.paused) {
          for (const iv of silenceRun.intervals) {
            if (iv.approved && t >= iv.start && t < iv.end - 0.05) {
              v.currentTime = iv.end;
              break;
            }
          }
        }
      }
      raf = requestAnimationFrame(loop);
    };
    raf = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(raf);
  }, [previewCuts, silenceRun]);

  const seek = useCallback((t) => {
    const v = videoRef.current;
    if (v && !isNaN(t)) {
      v.currentTime = Math.max(0, Math.min(t, v.duration || t));
      setCurrentTime(v.currentTime);
    }
  }, []);

  // ---------------- keyboard shortcuts
  useEffect(() => {
    const onKey = (e) => {
      const mod = e.metaKey || e.ctrlKey;
      if (mod && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setCmdOpen((o) => !o);
      } else if (mod && e.key.toLowerCase() === "l") {
        e.preventDefault();
        setChatOpen((o) => !o);
      } else if (e.key === " " && !["INPUT", "TEXTAREA"].includes(document.activeElement?.tagName)) {
        e.preventDefault();
        const v = videoRef.current;
        if (v) v.paused ? v.play() : v.pause();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  // ---------------- agent triggers
  const requireMedia = () => {
    if (!activeMedia) {
      toast.error("Upload a main video first");
      return false;
    }
    return true;
  };
  const requireTranscript = () => {
    if (!requireMedia()) return false;
    if (!transcript) {
      toast.error("Transcript needed — wait for transcription to finish");
      return false;
    }
    return true;
  };

  const runSilence = async (params = {}) => {
    if (!requireMedia()) return;
    await api.post(`/media/${activeMedia.id}/agents/silence`, params);
    toast.info("Silence Agent started");
  };
  const runRetake = async () => {
    if (!requireTranscript()) return;
    await api.post(`/media/${activeMedia.id}/agents/retake`);
    toast.info("Retake Agent started");
  };
  const runBrollSuggest = async () => {
    if (!requireTranscript()) return;
    if (!brollMedia.length) {
      toast.error("Upload b-roll clips first");
      setActivePanel("broll");
      return;
    }
    await api.post(`/media/${activeMedia.id}/agents/broll-suggest`);
    toast.info("B-Roll Agent started");
  };
  const updateCaptions = async (settings) => {
    const res = await api.put(`/projects/${id}/captions`, settings);
    setCaptionSettings(res.data);
  };

  const activeJobsForBadge = jobs.filter((j) => j.status === "running" || j.status === "queued");

  return (
    <div className="h-screen flex flex-col bg-background text-foreground overflow-hidden">
      {/* Top bar */}
      <div className="h-12 flex items-center justify-between px-3 border-b border-border/60 bg-[hsl(var(--surface-1))] shrink-0">
        <div className="flex items-center gap-2 min-w-0">
          <Button variant="ghost" size="icon" data-testid="editor-back-button" onClick={() => navigate("/")}> 
            <ArrowLeft className="w-4 h-4" />
          </Button>
          <span className="font-mono text-xs text-primary tracking-widest">FRAME</span>
          <span className="text-muted-foreground">/</span>
          <span data-testid="editor-topbar-project-name" className="font-medium truncate max-w-[240px]">
            {project?.name || "…"}
          </span>
        </div>
        <div className="flex items-center gap-2">
          {activeJobsForBadge.map((j) => (
            <Badge key={j.id} variant="outline" className="gap-1.5 border-primary/40 text-primary animate-pulse font-mono text-[11px]">
              <Loader2 className="w-3 h-3 animate-spin" />
              {JOB_LABELS[j.type] || j.type} {Math.round((j.progress || 0) * 100)}%
            </Badge>
          ))}
        </div>
        <div className="flex items-center gap-2">
          <Button
            data-testid="editor-topbar-command-hint"
            variant="outline"
            size="sm"
            className="gap-1.5 text-muted-foreground font-mono text-xs"
            onClick={() => setCmdOpen(true)}
          >
            <Command className="w-3.5 h-3.5" /> K
          </Button>
          <Button
            data-testid="editor-chat-toggle"
            variant={chatOpen ? "secondary" : "outline"}
            size="sm"
            className="gap-1.5"
            onClick={() => setChatOpen((o) => !o)}
          >
            <MessageSquare className="w-3.5 h-3.5" /> Chat
          </Button>
          <Button data-testid="editor-topbar-export-button" size="sm" className="gap-1.5" onClick={() => setExportOpen(true)}>
            <Download className="w-3.5 h-3.5" /> Export
          </Button>
        </div>
      </div>

      {/* Workspace */}
      <div className="flex-1 flex min-h-0">
        <ActivityBar active={activePanel} onChange={setActivePanel} />

        <div data-testid="editor-left-panel" className="w-[340px] shrink-0 bg-[hsl(var(--surface-1))] border-r border-border/60 flex flex-col min-h-0">
          {activePanel === "media" && (
            <MediaPanel
              projectId={id}
              mainMedia={mainMedia}
              brollMedia={brollMedia}
              activeMediaId={activeMediaId}
              onSelect={setActiveMediaId}
              onChanged={fetchProject}
              jobs={jobs}
            />
          )}
          {activePanel === "transcript" && (
            <TranscriptPanel transcript={transcript} currentTime={currentTime} onSeek={seek} media={activeMedia} />
          )}
          {activePanel === "silence" && (
            <SilencePanel
              media={activeMedia}
              run={silenceRun}
              jobs={jobs}
              onRun={runSilence}
              onChanged={() => activeMedia && fetchSilence(activeMedia.id)}
              previewCuts={previewCuts}
              setPreviewCuts={setPreviewCuts}
              onSeek={seek}
            />
          )}
          {activePanel === "retake" && (
            <RetakePanel media={activeMedia} run={retakeRun} jobs={jobs} onRun={runRetake}
              onChanged={() => activeMedia && fetchRetakes(activeMedia.id)} onSeek={seek} />
          )}
          {activePanel === "captions" && (
            <CaptionsPanel media={activeMedia} settings={captionSettings} onUpdate={updateCaptions} transcript={transcript} />
          )}
          {activePanel === "broll" && (
            <BRollPanel
              projectId={id}
              media={activeMedia}
              brollMedia={brollMedia}
              run={brollRun}
              jobs={jobs}
              onRun={runBrollSuggest}
              onChanged={fetchProject}
              onPlaced={() => activeMedia && (fetchTimeline(activeMedia.id), fetchBroll(activeMedia.id))}
              onSeek={seek}
            />
          )}
          {activePanel === "exports" && <ExportsPanel exports={exports} onOpenExport={() => setExportOpen(true)} />}
        </div>

        {/* Center stage */}
        <div className="flex-1 flex flex-col min-w-0 min-h-0">
          <VideoStage
            videoRef={videoRef}
            media={activeMedia}
            currentTime={currentTime}
            captionSettings={captionSettings}
            captionBlocks={captionBlocks}
            placements={timeline.placements || []}
            jobs={activeJobsForBadge}
            projectId={id}
            onGenerated={fetchProject}
          />
          <Timeline
            duration={activeMedia?.duration || 0}
            currentTime={currentTime}
            onSeek={seek}
            silenceRun={silenceRun}
            captionBlocks={captionBlocks}
            placements={timeline.placements || []}
            brollMedia={brollMedia}
            peaks={peaks}
            onRemovePlacement={async (pid) => {
              await api.post(`/media/${activeMedia.id}/timeline/remove-placement`, { placement_id: pid });
              fetchTimeline(activeMedia.id);
            }}
          />
        </div>

        {chatOpen && (
          <ChatPane projectId={id} mediaId={activeMediaId} onSeek={seek} onClose={() => setChatOpen(false)} />
        )}
      </div>

      <CommandPalette
        open={cmdOpen}
        setOpen={setCmdOpen}
        transcript={transcript}
        onSeek={seek}
        actions={{
          runSilence: () => runSilence(),
          runRetake,
          runBrollSuggest,
          openExport: () => setExportOpen(true),
          enableCaptions: (preset) => updateCaptions({ enabled: true, preset }),
          showPanel: setActivePanel,
        }}
      />

      <ExportDialog
        open={exportOpen}
        setOpen={setExportOpen}
        media={activeMedia}
        captionSettings={captionSettings}
        exports={exports}
        jobs={jobs}
        onStarted={fetchExports}
      />

      <div className="h-6 shrink-0 border-t border-border/60 bg-[hsl(var(--surface-2))] px-3 flex items-center justify-between">
        <span className="font-mono text-[11px] text-muted-foreground">
          {activeMedia ? `${activeMedia.filename} · ${fmtTime(activeMedia.duration)}` : "no media"}
        </span>
        <span className="font-mono text-[11px] text-muted-foreground">
          ⌘K commands · ⌘L chat · space play/pause
        </span>
      </div>
    </div>
  );
}
