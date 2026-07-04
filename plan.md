# FRAME (Web) — Development Plan

## 1) Objectives
- Prove the **core workflow** works end-to-end with real media ops: uploadable video → transcription (word timestamps) → silence detection + LLM pause classification → caption generation → export variants.
- Build a **v1 web app MVP** (React + FastAPI + MongoDB) that feels like an AI-native editor: projects, IDE-like layout, timeline + transcript sync, agents, AI chat + command palette, export/download.
- Add “other functionality” from PRD v1 scope: **Retake Agent** and **B-Roll semantic matching** (MVP-level), with clear UX and safe defaults.

---

## 2) Implementation Steps

### Phase 1 — Core POC (Isolation) 
**Goal:** Do not start full app until this passes reliably.

**Web research (best practices + gotchas)**
- Validate: FFmpeg `silencedetect` usage/thresholds, faster-whisper word-level timestamps on CPU, HTTP range streaming for MP4, SRT burn-in with FFmpeg filters.

**Build `test_core.py` (single script) that runs locally in repo**
1. **Generate a synthetic test video**
   - Use `gTTS` to create 2–3 spoken segments + intentional silences.
   - Stitch with FFmpeg into one MP4 (talking-head style audio track).
2. **Transcribe via faster-whisper (CPU)**
   - Use tiny/base model; produce **word-level** timestamps JSON.
   - Verify schema: segments → words with start/end.
3. **Silence detection**
   - Run `ffmpeg -af silencedetect` and parse silence intervals.
4. **LLM pause classification** (Emergent LLM key)
   - Send candidate silence intervals + surrounding transcript context.
   - Expect strict JSON: `{intervals:[{start,end,label,confidence,reason}]}`.
5. **Caption outputs**
   - Convert word timestamps → caption blocks (SRT + VTT).
6. **Export ops**
   - Cut+concat “remove” intervals into rough-cut MP4.
   - Burn-in SRT to MP4.
   - Produce 9:16 crop export.
   - Produce MP3 audio-only export.
7. **POC pass criteria**
   - All artifacts created + playable, timestamps non-empty, intervals parsed, LLM returns valid JSON, no manual steps.

**Fix-until-works loop**
- Iterate until POC is 100% green before Phase 2.

**User stories (Phase 1)**
1. As a developer, I can run one script and produce a playable test video with intentional silences.
2. As a developer, I get word-level timestamps from faster-whisper on CPU.
3. As a developer, I detect silence intervals with FFmpeg and parse them into structured data.
4. As a developer, I classify pauses via LLM into keep/remove/uncertain with confidence JSON.
5. As a developer, I export rough-cut MP4 + burned captions + vertical crop + MP3 without errors.

---

### Phase 2 — V1 App Development (MVP)
**Goal:** Ship a working editor-like experience around the proven core.

**2.1 UX + visual direction (design_agent first)**
- Fresh design proposal, but keep IDE productivity principles: left nav, explorer, center preview, bottom timeline, right chat.
- Define key components + states: upload empty state, processing states, job progress, error toasts, segment review UI.

**2.2 Backend (FastAPI + MongoDB + disk storage)**
- Data model (Mongo): Projects, MediaAssets, Transcripts, AgentRuns, Cuts, Captions, BRollAssets, Exports, Jobs.
- Media storage: save to `/data/projects/{projectId}/...` with db pointers.
- HTTP **range streaming endpoint** for video playback.
- Background jobs (simple queue): transcription, silence agent, captions, retake, b-roll tagging, exports.
- Core endpoints (MVP):
  - Projects: create/list/get/delete
  - Upload: raw footage + b-roll upload
  - Jobs: start + status polling
  - Transcript: get transcript + search
  - Agents: run silence / captions / retake / b-roll suggest
  - Timeline: save/load timeline state (clips, cuts, b-roll placements)
  - Export: create export (preset) + download
- Integrations:
  - faster-whisper local
  - FFmpeg subprocess wrappers
  - emergentintegrations LLM calls (chat + agents)

**2.3 Frontend (React + Tailwind + shadcn)**
- Screens:
  - Project list + create
  - Project editor (main IDE layout)
- Editor layout modules:
  - Activity bar (tools), Explorer (media + transcript), Center Player, Timeline, Right AI Chat.
  - Command Palette (Cmd+K): run agent actions, transcript search/jump, export presets.
- Timeline MVP:
  - Track rows: Video, Audio (waveform peaks), Captions.
  - Render cut segments color-coded (keep/uncertain/remove) with confidence.
  - Click segment/word → seek player.
- Transcript MVP:
  - Word chips (or grouped tokens) synced to playback; click to seek.
  - Search box + jump results.
- Agent panels:
  - Silence review: list intervals with approve/reject toggles + apply + undo.
  - Caption styles: presets + preview overlay.
  - Retake: grouped takes + “use best” suggestion.
  - B-roll: suggestions list; click “place” at timestamp.
- AI chat:
  - Natural language commands → backend parses → executes agent/tool → returns actions + status.

**2.4 End-to-end testing (Phase 2 conclusion)**
- Run `testing_agent_v3`: project creation → upload → transcribe → silence agent preview/apply → captions → export download.
- Fix all broken flows before moving on.

**User stories (Phase 2)**
1. As a creator, I create a project and upload a raw video, then watch it in the preview player.
2. As a creator, I see an auto-generated transcript and click words to jump playback.
3. As a creator, I run Silence Agent, review proposed cuts with confidence, and apply/undo them.
4. As a creator, I choose a caption style preset and see captions overlayed during playback.
5. As a creator, I export a YouTube 16:9 MP4 and download it from the app.

---

### Phase 3 — “Other Functionality” (Retake + B-Roll + smarter chat)
**Goal:** Deliver the remaining v1 scope with MVP-quality robustness.

**Retake Agent (FRAME-003) MVP**
- Detect repeated takes via transcript similarity windows.
- LLM scoring (clarity/energy/pacing) + confidence; UI compare + “apply best” to timeline.

**B-Roll Agent (FRAME-005) MVP**
- B-roll upload library per project.
- Auto-tagging:
  - LLM text tags from filename + optional user notes (MVP).
  - (Optional) add thumbnail frame extraction via FFmpeg; later add vision tagging.
- Semantic matching:
  - Use LLM to map transcript segments → suggested b-roll tags.
  - Rank suggestions; “place” creates an overlay clip on video track.

**AI Chat + command execution**
- Intent parsing: trim silences, add captions, export preset, find phrase, suggest b-roll.
- Safety: confirmation steps before destructive timeline edits.

**Testing (Phase 3 conclusion)**
- Run `testing_agent_v3` focusing on: retake workflow + b-roll suggestion placement + exports still OK.

**User stories (Phase 3)**
1. As a creator, I run Retake Agent and see repeated takes grouped with scores.
2. As a creator, I accept the “best take” suggestion and the timeline updates.
3. As a creator, I upload a b-roll library and see it organized with tags.
4. As a creator, I get b-roll suggestions for specific transcript moments and place them on the timeline.
5. As a creator, I type “export vertical for reels” in chat and the correct export is generated.

---

### Phase 4 — Polish, reliability, performance
- Improve timeline performance (virtualized rendering), better waveform generation/caching.
- Better caption rendering (karaoke highlight optional) + more presets.
- More export presets + progress UI + cancellation.
- Hardening: corrupted upload handling, job retries, cleanup of temp files.
- (Optional, ask before implementing) auth + user accounts; note it complicates automated testing.

**User stories (Phase 4)**
1. As a creator, I can resume work after refresh and my project state persists.
2. As a creator, I see accurate progress for long-running transcriptions/exports.
3. As a creator, I can cancel a stuck export and retry.
4. As a creator, I can manage storage by deleting old exports and caches.
5. As a creator, I experience smooth playback and timeline interactions on typical projects.

---

## 3) Next Actions
1. Execute Phase 1: implement and run `test_core.py` until fully green.
2. Request design_agent output for Phase 2 layout + component specs.
3. Scaffold backend (FastAPI) + frontend (React) with minimal bulk writes; wire upload → job → status → playback.
4. Implement transcription → silence agent → captions → export endpoints using the exact codepaths proven in POC.

---

## 4) Success Criteria
- **POC:** one-command script reliably creates rough-cut + burned captions + vertical + MP3; LLM JSON classification validated.
- **V1 App:** user can complete: project → upload → transcript → silence review/apply/undo → caption preset → export + download.
- **Retake + B-roll:** retake grouping/scoring works on sample footage; b-roll tagging + suggestions can be placed on timeline.
- **Stability:** no broken core flows under end-to-end testing; clear error states and recoverable jobs.