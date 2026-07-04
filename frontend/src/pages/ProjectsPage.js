import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { toast } from "sonner";
import { Clapperboard, Film, Plus, Trash2, Sparkles } from "lucide-react";
import { api, thumbUrl, fmtTime } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Card } from "@/components/ui/card";
import {
  Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger, DialogFooter,
} from "@/components/ui/dialog";

export default function ProjectsPage() {
  const [projects, setProjects] = useState(null);
  const [name, setName] = useState("");
  const [open, setOpen] = useState(false);
  const [creating, setCreating] = useState(false);
  const navigate = useNavigate();

  const load = useCallback(async () => {
    try {
      const res = await api.get("/projects");
      setProjects(res.data);
    } catch (e) {
      toast.error("Failed to load projects");
    }
  }, []);

  useEffect(() => { load(); }, [load]);

  const createProject = async () => {
    if (!name.trim()) return;
    setCreating(true);
    try {
      const res = await api.post("/projects", { name });
      setOpen(false);
      navigate(`/project/${res.data.id}`);
    } catch (e) {
      toast.error("Could not create project");
    } finally {
      setCreating(false);
    }
  };

  const deleteProject = async (e, id) => {
    e.stopPropagation();
    try {
      await api.delete(`/projects/${id}`);
      toast.success("Project deleted");
      load();
    } catch {
      toast.error("Delete failed");
    }
  };

  return (
    <div className="min-h-screen bg-background relative">
      <div className="pointer-events-none absolute inset-x-0 top-0 h-64 bg-[radial-gradient(60%_60%_at_20%_0%,hsla(188,92%,45%,0.14)_0%,transparent_60%)]" />
      <div className="max-w-6xl mx-auto px-6 py-10 relative">
        <div className="flex items-end justify-between mb-10">
          <div>
            <div className="flex items-center gap-2 text-primary mb-2">
              <Clapperboard className="w-6 h-6" />
              <span className="font-mono text-xs tracking-widest uppercase">AI-Native Video Editor</span>
            </div>
            <h1 className="text-4xl sm:text-5xl font-semibold tracking-tight">FRAME</h1>
            <p className="text-muted-foreground mt-2 max-w-xl">
              Drop raw footage. Agents remove silences, pick best takes, write captions and suggest b-roll. You do the final 20%.
            </p>
          </div>
          <Dialog open={open} onOpenChange={setOpen}>
            <DialogTrigger asChild>
              <Button data-testid="projects-create-button" size="lg" className="gap-2">
                <Plus className="w-4 h-4" /> New Project
              </Button>
            </DialogTrigger>
            <DialogContent className="bg-[hsl(var(--surface-1))]">
              <DialogHeader><DialogTitle>Create project</DialogTitle></DialogHeader>
              <Input
                data-testid="projects-create-name-input"
                placeholder="My next video…"
                value={name}
                onChange={(e) => setName(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && createProject()}
                autoFocus
              />
              <DialogFooter>
                <Button data-testid="projects-create-confirm-button" onClick={createProject} disabled={creating || !name.trim()}>
                  {creating ? "Creating…" : "Create & open editor"}
                </Button>
              </DialogFooter>
            </DialogContent>
          </Dialog>
        </div>

        {projects === null ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {[...Array(3)].map((_, i) => (
              <div key={i} className="h-56 rounded-xl bg-[hsl(var(--surface-2))] animate-pulse" />
            ))}
          </div>
        ) : projects.length === 0 ? (
          <div className="rounded-2xl border border-dashed border-border/70 bg-[hsl(var(--surface-1))] p-16 text-center">
            <Sparkles className="w-10 h-10 text-primary mx-auto mb-4" />
            <h2 className="text-xl font-medium mb-2">No projects yet</h2>
            <p className="text-muted-foreground mb-6">Create your first project and let the agents do the rough cut.</p>
            <Button data-testid="projects-empty-create-button" onClick={() => setOpen(true)} className="gap-2">
              <Plus className="w-4 h-4" /> Create project
            </Button>
          </div>
        ) : (
          <div data-testid="projects-grid" className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {projects.map((p) => (
              <Card
                key={p.id}
                data-testid="project-card"
                onClick={() => navigate(`/project/${p.id}`)}
                className="group cursor-pointer overflow-hidden bg-[hsl(var(--surface-1))] border-border/60 hover:border-primary/50 transition-colors duration-150"
              >
                <div className="aspect-video bg-[hsl(var(--surface-2))] grid place-items-center overflow-hidden">
                  {p.thumbnail_media_id ? (
                    <img src={thumbUrl(p.thumbnail_media_id)} alt="" className="w-full h-full object-cover" />
                  ) : (
                    <Film className="w-10 h-10 text-muted-foreground/50" />
                  )}
                </div>
                <div className="p-4 flex items-center justify-between">
                  <div className="min-w-0">
                    <div className="font-medium truncate">{p.name}</div>
                    <div className="font-mono text-xs text-muted-foreground mt-1">
                      {p.duration ? fmtTime(p.duration) : "empty"} · {p.media_count} file{p.media_count === 1 ? "" : "s"}
                    </div>
                  </div>
                  <Button
                    data-testid="project-delete-button"
                    variant="ghost"
                    size="icon"
                    className="opacity-0 group-hover:opacity-100 text-muted-foreground hover:text-destructive"
                    onClick={(e) => deleteProject(e, p.id)}
                  >
                    <Trash2 className="w-4 h-4" />
                  </Button>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
