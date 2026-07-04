"""FRAME — AI-Native Video Editor backend (FastAPI + MongoDB)."""
import asyncio
import logging
import os
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import APIRouter, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, PlainTextResponse, StreamingResponse
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel
from pymongo import MongoClient
from starlette.middleware.cors import CORSMiddleware

import captions as cap
import ffmpeg_utils as ff
import llm_agents as agents
import transcription

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

mongo_url = os.environ["MONGO_URL"]
db_name = os.environ["DB_NAME"]
client = AsyncIOMotorClient(mongo_url)
db = client[db_name]
sync_db = MongoClient(mongo_url)[db_name]  # used inside worker threads for progress updates

UPLOAD_DIR = ROOT_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

app = FastAPI(title="FRAME API")
api = APIRouter(prefix="/api")

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("frame")


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def nid():
    return str(uuid.uuid4())


# ------------------------------------------------------------------ models
class ProjectCreate(BaseModel):
    name: str


class IntervalUpdate(BaseModel):
    approved: bool


class SilenceParams(BaseModel):
    noise_db: float = -35
    min_duration: float = 0.8


class CaptionSettings(BaseModel):
    enabled: bool = True
    preset: str = "youtube"


class RetakeSelect(BaseModel):
    group_id: int
    take_index: int
    applied: bool = True


class PlaceSuggestion(BaseModel):
    suggestion_idx: int


class PlacementRemove(BaseModel):
    placement_id: str


class ExportRequest(BaseModel):
    preset: str  # youtube | vertical | podcast | srt | vtt
    burn_captions: bool = False
    apply_cuts: bool = True


class ChatMessage(BaseModel):
    message: str
    media_id: Optional[str] = None


# ------------------------------------------------------------------ job runner
async def create_job(project_id, jtype, media_id=None, message=""):
    job = {"id": nid(), "project_id": project_id, "media_id": media_id, "type": jtype,
           "status": "queued", "progress": 0.0, "message": message, "result": None,
           "created_at": now_iso(), "updated_at": now_iso()}
    await db.jobs.insert_one({**job})
    return job


async def set_job(job_id, **fields):
    fields["updated_at"] = now_iso()
    await db.jobs.update_one({"id": job_id}, {"$set": fields})


def sync_set_progress(job_id, progress, message=None):
    upd = {"progress": round(float(progress), 3), "updated_at": now_iso()}
    if message:
        upd["message"] = message
    sync_db.jobs.update_one({"id": job_id}, {"$set": upd})


def spawn(coro):
    asyncio.get_event_loop().create_task(coro)


async def run_job(job_id, fn):
    await set_job(job_id, status="running")
    try:
        result = await fn()
        await set_job(job_id, status="completed", progress=1.0, result=result)
    except Exception as e:
        logger.exception("job %s failed", job_id)
        await set_job(job_id, status="failed", message=str(e)[:500])


# ------------------------------------------------------------------ helpers
async def get_media_or_404(media_id):
    m = await db.media.find_one({"id": media_id}, {"_id": 0})
    if not m:
        raise HTTPException(404, "media not found")
    return m


async def compute_remove_ranges(media_id):
    """Approved silence removals + non-selected retake takes (applied groups)."""
    ranges = []
    run = await db.silence_runs.find_one({"media_id": media_id}, {"_id": 0}, sort=[("created_at", -1)])
    if run and run.get("applied"):
        for iv in run["intervals"]:
            if iv.get("approved"):
                ranges.append((iv["start"], iv["end"]))
    rrun = await db.retake_runs.find_one({"media_id": media_id}, {"_id": 0}, sort=[("created_at", -1)])
    if rrun:
        for g in rrun.get("groups", []):
            if g.get("applied"):
                sel = g.get("selected_index", g.get("best_index", 0))
                for i, t in enumerate(g["takes"]):
                    if i != sel:
                        ranges.append((t["start"], t["end"]))
    return ranges


async def get_caption_blocks(media_id, preset):
    tr = await db.transcripts.find_one({"media_id": media_id}, {"_id": 0})
    if not tr or not tr.get("words"):
        return None
    return cap.build_caption_blocks(tr["words"], preset)


# ------------------------------------------------------------------ core pipeline jobs
async def job_transcribe(media, job_id):
    path = Path(media["path"])
    wav = path.parent / f"{media['id']}_16k.wav"
    await set_job(job_id, message="Extracting audio", progress=0.05)
    await asyncio.to_thread(ff.extract_wav16k, path, wav)
    await set_job(job_id, message="Transcribing with Whisper", progress=0.1)
    duration = media.get("duration", 0)

    def do():
        return transcription.transcribe_wav(wav, duration, lambda p: sync_set_progress(job_id, 0.1 + p * 0.85))

    result = await asyncio.to_thread(do)
    doc = {"id": nid(), "project_id": media["project_id"], "media_id": media["id"],
           "language": result["language"], "words": result["words"],
           "segments": result["segments"], "created_at": now_iso()}
    await db.transcripts.delete_many({"media_id": media["id"]})
    await db.transcripts.insert_one({**doc})
    await db.media.update_one({"id": media["id"]}, {"$set": {"status": "ready", "transcribed": True}})
    return {"words": len(result["words"]), "segments": len(result["segments"])}


async def job_silence(media, params: SilenceParams, job_id):
    await set_job(job_id, message="Detecting silences", progress=0.15)
    intervals = await asyncio.to_thread(ff.detect_silences, media["path"], params.noise_db, params.min_duration)
    tr = await db.transcripts.find_one({"media_id": media["id"]}, {"_id": 0})
    words = tr["words"] if tr else []
    await set_job(job_id, message="Classifying pauses with AI", progress=0.5)
    classified, err = await agents.classify_silences(intervals, words)
    run = {"id": nid(), "project_id": media["project_id"], "media_id": media["id"],
           "intervals": classified, "applied": False, "params": params.model_dump(),
           "llm_error": err, "created_at": now_iso()}
    await db.silence_runs.insert_one({**run})
    return {"run_id": run["id"], "intervals": len(classified),
            "removable": sum(1 for c in classified if c["label"] == "remove")}


async def job_retake(media, job_id):
    tr = await db.transcripts.find_one({"media_id": media["id"]}, {"_id": 0})
    if not tr:
        raise RuntimeError("Transcript required — transcribe the video first")
    await set_job(job_id, message="Analyzing takes with AI", progress=0.4)
    groups = await agents.analyze_retakes(tr["segments"])
    run = {"id": nid(), "project_id": media["project_id"], "media_id": media["id"],
           "groups": groups, "created_at": now_iso()}
    await db.retake_runs.insert_one({**run})
    return {"run_id": run["id"], "groups": len(groups)}


async def job_broll_tag(media, job_id):
    await set_job(job_id, message="Tagging b-roll with AI", progress=0.4)
    tags, desc = await agents.tag_broll(media["filename"], media.get("duration", 0))
    await db.media.update_one({"id": media["id"]}, {"$set": {"tags": tags, "description": desc, "status": "ready"}})
    return {"tags": tags}


async def job_broll_suggest(media, job_id):
    tr = await db.transcripts.find_one({"media_id": media["id"]}, {"_id": 0})
    if not tr:
        raise RuntimeError("Transcript required — transcribe the video first")
    broll = await db.media.find({"project_id": media["project_id"], "kind": "broll"}, {"_id": 0}).to_list(100)
    if not broll:
        raise RuntimeError("No b-roll clips in library — upload some first")
    await set_job(job_id, message="Matching b-roll to transcript", progress=0.4)
    suggestions = await agents.suggest_broll(tr["segments"], broll)
    run = {"id": nid(), "project_id": media["project_id"], "media_id": media["id"],
           "suggestions": suggestions, "created_at": now_iso()}
    await db.broll_runs.insert_one({**run})
    return {"run_id": run["id"], "suggestions": len(suggestions)}


async def job_export(media, req: ExportRequest, export_id, job_id):
    proj_dir = UPLOAD_DIR / media["project_id"]
    exports_dir = proj_dir / "exports"
    exports_dir.mkdir(parents=True, exist_ok=True)
    settings = await db.caption_settings.find_one({"project_id": media["project_id"]}, {"_id": 0}) or {}
    preset_name = settings.get("preset", "youtube")

    keeps = None
    if req.apply_cuts:
        removes = await compute_remove_ranges(media["id"])
        if removes:
            keeps = ff.compute_keep_segments(media["duration"], removes)

    ext = {"youtube": "mp4", "vertical": "mp4", "podcast": "mp3", "srt": "srt", "vtt": "vtt"}[req.preset]
    out_path = exports_dir / f"{export_id}.{ext}"

    if req.preset in ("srt", "vtt"):
        blocks = await get_caption_blocks(media["id"], preset_name)
        if not blocks:
            raise RuntimeError("Transcript required for captions export")
        content = cap.blocks_to_srt(blocks) if req.preset == "srt" else cap.blocks_to_vtt(blocks)
        out_path.write_text(content)
    elif req.preset == "podcast":
        await set_job(job_id, message="Rendering MP3", progress=0.4)
        await asyncio.to_thread(ff.export_audio_mp3, media["path"], out_path, keeps)
    else:
        srt_path, style = None, None
        if req.burn_captions:
            blocks = await get_caption_blocks(media["id"], preset_name)
            if blocks:
                srt_path = exports_dir / f"{export_id}_burn.srt"
                srt_path.write_text(cap.blocks_to_srt(blocks))
                style = cap.CAPTION_PRESETS.get(preset_name, {}).get("burn_style")
        await set_job(job_id, message="Rendering video", progress=0.35)
        await asyncio.to_thread(ff.export_video, media["path"], out_path, keeps, srt_path, style,
                                req.preset == "vertical")

    size = out_path.stat().st_size
    await db.exports.update_one({"id": export_id}, {"$set": {
        "status": "completed", "path": str(out_path), "size": size, "completed_at": now_iso()}})
    return {"export_id": export_id, "size": size}


SAMPLE_SCRIPT = [
    ("speech", "Welcome back to the channel. Today we are diving into AI powered video editing."),
    ("gap", 2.6),
    ("speech", "FRAME automatically removes silences, picks your best takes, and writes captions for you."),
    ("gap", 3.2),
    ("speech", "Let me try that intro again."),
    ("gap", 1.0),
    ("speech", "Welcome back to the channel. Today we explore the world of AI powered video editing."),
    ("gap", 2.8),
    ("speech", "If you enjoy this video, subscribe for more creator workflow deep dives."),
]


async def job_sample(project_id, job_id):
    proj_dir = UPLOAD_DIR / project_id
    proj_dir.mkdir(parents=True, exist_ok=True)
    media_id = nid()
    out_path = proj_dir / f"{media_id}.mp4"
    await set_job(job_id, message="Generating demo footage (TTS + FFmpeg)", progress=0.2)
    info = await asyncio.to_thread(ff.generate_sample_video, proj_dir / "sample_work", SAMPLE_SCRIPT, out_path)
    thumb = proj_dir / f"{media_id}_thumb.jpg"
    await asyncio.to_thread(ff.make_thumbnail, out_path, thumb)
    media = {"id": media_id, "project_id": project_id, "kind": "main",
             "filename": "frame_demo_footage.mp4", "path": str(out_path),
             "thumbnail": str(thumb), "duration": info["duration"], "width": info["width"],
             "height": info["height"], "status": "processing", "transcribed": False,
             "tags": [], "created_at": now_iso()}
    await db.media.insert_one({**media})
    await set_job(job_id, message="Demo footage ready — starting transcription", progress=0.9)
    tjob = await create_job(project_id, "transcribe", media_id, "Transcribing demo footage")
    spawn(run_job(tjob["id"], lambda: job_transcribe(media, tjob["id"])))
    return {"media_id": media_id, "duration": info["duration"]}


# ------------------------------------------------------------------ project routes
@api.get("/")
async def root():
    return {"message": "FRAME API", "status": "ok"}


@api.post("/projects")
async def create_project(body: ProjectCreate):
    proj = {"id": nid(), "name": body.name.strip() or "Untitled Project",
            "created_at": now_iso(), "updated_at": now_iso()}
    await db.projects.insert_one({**proj})
    return proj


@api.get("/projects")
async def list_projects():
    projects = await db.projects.find({}, {"_id": 0}).sort("created_at", -1).to_list(200)
    for p in projects:
        main = await db.media.find_one({"project_id": p["id"], "kind": "main"}, {"_id": 0})
        p["media_count"] = await db.media.count_documents({"project_id": p["id"]})
        p["thumbnail_media_id"] = main["id"] if main and main.get("thumbnail") else None
        p["duration"] = main["duration"] if main else 0
    return projects


@api.get("/projects/{project_id}")
async def get_project(project_id: str):
    p = await db.projects.find_one({"id": project_id}, {"_id": 0})
    if not p:
        raise HTTPException(404, "project not found")
    media = await db.media.find({"project_id": project_id}, {"_id": 0}).sort("created_at", 1).to_list(200)
    return {**p, "media": media}


@api.delete("/projects/{project_id}")
async def delete_project(project_id: str):
    await db.projects.delete_one({"id": project_id})
    for coll in (db.media, db.transcripts, db.jobs, db.silence_runs, db.retake_runs,
                 db.broll_runs, db.exports, db.chat_messages, db.caption_settings, db.timelines):
        await coll.delete_many({"project_id": project_id})
    shutil.rmtree(UPLOAD_DIR / project_id, ignore_errors=True)
    return {"deleted": True}


# ------------------------------------------------------------------ media routes
@api.post("/projects/{project_id}/upload")
async def upload_media(project_id: str, file: UploadFile = File(...), kind: str = "main"):
    proj = await db.projects.find_one({"id": project_id}, {"_id": 0})
    if not proj:
        raise HTTPException(404, "project not found")
    if kind not in ("main", "broll"):
        raise HTTPException(400, "kind must be main or broll")
    proj_dir = UPLOAD_DIR / project_id
    proj_dir.mkdir(parents=True, exist_ok=True)
    media_id = nid()
    suffix = Path(file.filename or "video.mp4").suffix or ".mp4"
    dest = proj_dir / f"{media_id}{suffix}"
    with open(dest, "wb") as f:
        while chunk := await file.read(1024 * 1024):
            f.write(chunk)
    try:
        info = await asyncio.to_thread(ff.probe, dest)
    except Exception:
        dest.unlink(missing_ok=True)
        raise HTTPException(400, "Could not read media file — is it a valid video?")
    thumb = proj_dir / f"{media_id}_thumb.jpg"
    try:
        await asyncio.to_thread(ff.make_thumbnail, dest, thumb, min(1.0, info["duration"] / 3))
    except Exception:
        thumb = None
    media = {"id": media_id, "project_id": project_id, "kind": kind,
             "filename": file.filename or dest.name, "path": str(dest),
             "thumbnail": str(thumb) if thumb else None, "duration": info["duration"],
             "width": info["width"], "height": info["height"], "status": "processing",
             "transcribed": False, "tags": [], "created_at": now_iso()}
    await db.media.insert_one({**media})

    if kind == "main":
        job = await create_job(project_id, "transcribe", media_id, "Transcribing")
        spawn(run_job(job["id"], lambda: job_transcribe(media, job["id"])))
    else:
        job = await create_job(project_id, "broll_tag", media_id, "Tagging b-roll")
        spawn(run_job(job["id"], lambda: job_broll_tag(media, job["id"])))
    return {"media": media, "job_id": job["id"]}


@api.post("/projects/{project_id}/sample")
async def generate_sample(project_id: str):
    proj = await db.projects.find_one({"id": project_id}, {"_id": 0})
    if not proj:
        raise HTTPException(404, "project not found")
    job = await create_job(project_id, "sample", None, "Generating demo footage")
    spawn(run_job(job["id"], lambda: job_sample(project_id, job["id"])))
    return {"job_id": job["id"]}


@api.get("/media/{media_id}/stream")
async def stream_media(media_id: str, request: Request):
    media = await get_media_or_404(media_id)
    path = Path(media["path"])
    if not path.exists():
        raise HTTPException(404, "file missing")
    file_size = path.stat().st_size
    range_header = request.headers.get("range")
    content_type = "video/mp4" if path.suffix != ".mp3" else "audio/mpeg"

    def iter_file(start, end):
        with open(path, "rb") as f:
            f.seek(start)
            remaining = end - start + 1
            while remaining > 0:
                data = f.read(min(1024 * 1024, remaining))
                if not data:
                    break
                remaining -= len(data)
                yield data

    if range_header:
        try:
            range_val = range_header.replace("bytes=", "")
            start_s, _, end_s = range_val.partition("-")
            start = int(start_s)
            end = int(end_s) if end_s else file_size - 1
        except ValueError:
            start, end = 0, file_size - 1
        end = min(end, file_size - 1)
        return StreamingResponse(iter_file(start, end), status_code=206, media_type=content_type,
                                 headers={"Content-Range": f"bytes {start}-{end}/{file_size}",
                                          "Accept-Ranges": "bytes",
                                          "Content-Length": str(end - start + 1)})
    return StreamingResponse(iter_file(0, file_size - 1), media_type=content_type,
                             headers={"Accept-Ranges": "bytes", "Content-Length": str(file_size)})


@api.get("/media/{media_id}/thumbnail")
async def media_thumbnail(media_id: str):
    media = await get_media_or_404(media_id)
    if not media.get("thumbnail") or not Path(media["thumbnail"]).exists():
        raise HTTPException(404, "no thumbnail")
    return FileResponse(media["thumbnail"], media_type="image/jpeg")


@api.get("/media/{media_id}/waveform")
async def media_waveform(media_id: str):
    media = await get_media_or_404(media_id)
    cached = await db.waveforms.find_one({"media_id": media_id}, {"_id": 0})
    if cached:
        return {"peaks": cached["peaks"]}
    peaks = await asyncio.to_thread(ff.waveform_peaks, media["path"])
    await db.waveforms.insert_one({"media_id": media_id, "peaks": peaks})
    return {"peaks": peaks}


@api.delete("/media/{media_id}")
async def delete_media(media_id: str):
    media = await get_media_or_404(media_id)
    Path(media["path"]).unlink(missing_ok=True)
    if media.get("thumbnail"):
        Path(media["thumbnail"]).unlink(missing_ok=True)
    await db.media.delete_one({"id": media_id})
    for coll in (db.transcripts, db.silence_runs, db.retake_runs, db.broll_runs, db.waveforms):
        await coll.delete_many({"media_id": media_id})
    return {"deleted": True}


# ------------------------------------------------------------------ transcript
@api.get("/media/{media_id}/transcript")
async def get_transcript(media_id: str):
    tr = await db.transcripts.find_one({"media_id": media_id}, {"_id": 0})
    if not tr:
        raise HTTPException(404, "no transcript yet")
    return tr


@api.get("/media/{media_id}/captions/blocks")
async def caption_blocks(media_id: str, preset: str = "youtube"):
    blocks = await get_caption_blocks(media_id, preset)
    if blocks is None:
        raise HTTPException(404, "no transcript yet")
    return {"preset": preset, "blocks": blocks}


@api.get("/media/{media_id}/captions.srt", response_class=PlainTextResponse)
async def captions_srt(media_id: str, preset: str = "youtube"):
    blocks = await get_caption_blocks(media_id, preset)
    if blocks is None:
        raise HTTPException(404, "no transcript yet")
    return cap.blocks_to_srt(blocks)


@api.get("/media/{media_id}/captions.vtt", response_class=PlainTextResponse)
async def captions_vtt(media_id: str, preset: str = "youtube"):
    blocks = await get_caption_blocks(media_id, preset)
    if blocks is None:
        raise HTTPException(404, "no transcript yet")
    return cap.blocks_to_vtt(blocks)


# ------------------------------------------------------------------ jobs
@api.get("/jobs/{job_id}")
async def get_job(job_id: str):
    job = await db.jobs.find_one({"id": job_id}, {"_id": 0})
    if not job:
        raise HTTPException(404, "job not found")
    return job


@api.get("/projects/{project_id}/jobs")
async def project_jobs(project_id: str, active: bool = False):
    q = {"project_id": project_id}
    if active:
        q["status"] = {"$in": ["queued", "running"]}
    return await db.jobs.find(q, {"_id": 0}).sort("created_at", -1).to_list(50)


# ------------------------------------------------------------------ silence agent
@api.post("/media/{media_id}/agents/silence")
async def run_silence(media_id: str, params: SilenceParams = SilenceParams()):
    media = await get_media_or_404(media_id)
    job = await create_job(media["project_id"], "silence", media_id, "Silence Agent running")
    spawn(run_job(job["id"], lambda: job_silence(media, params, job["id"])))
    return {"job_id": job["id"]}


@api.get("/media/{media_id}/silence")
async def get_silence(media_id: str):
    run = await db.silence_runs.find_one({"media_id": media_id}, {"_id": 0}, sort=[("created_at", -1)])
    if not run:
        raise HTTPException(404, "no silence run yet")
    return run


@api.put("/silence-runs/{run_id}/intervals/{idx}")
async def update_interval(run_id: str, idx: int, body: IntervalUpdate):
    run = await db.silence_runs.find_one({"id": run_id}, {"_id": 0})
    if not run or idx < 0 or idx >= len(run["intervals"]):
        raise HTTPException(404, "run/interval not found")
    await db.silence_runs.update_one({"id": run_id}, {"$set": {f"intervals.{idx}.approved": body.approved}})
    return {"ok": True}


@api.post("/silence-runs/{run_id}/apply")
async def apply_silence(run_id: str):
    r = await db.silence_runs.update_one({"id": run_id}, {"$set": {"applied": True}})
    if not r.matched_count:
        raise HTTPException(404, "run not found")
    return {"applied": True}


@api.post("/silence-runs/{run_id}/undo")
async def undo_silence(run_id: str):
    r = await db.silence_runs.update_one({"id": run_id}, {"$set": {"applied": False}})
    if not r.matched_count:
        raise HTTPException(404, "run not found")
    return {"applied": False}


# ------------------------------------------------------------------ retake agent
@api.post("/media/{media_id}/agents/retake")
async def run_retake(media_id: str):
    media = await get_media_or_404(media_id)
    job = await create_job(media["project_id"], "retake", media_id, "Retake Agent running")
    spawn(run_job(job["id"], lambda: job_retake(media, job["id"])))
    return {"job_id": job["id"]}


@api.get("/media/{media_id}/retakes")
async def get_retakes(media_id: str):
    run = await db.retake_runs.find_one({"media_id": media_id}, {"_id": 0}, sort=[("created_at", -1)])
    if not run:
        raise HTTPException(404, "no retake run yet")
    return run


@api.post("/retake-runs/{run_id}/select")
async def select_take(run_id: str, body: RetakeSelect):
    run = await db.retake_runs.find_one({"id": run_id}, {"_id": 0})
    if not run:
        raise HTTPException(404, "run not found")
    for gi, g in enumerate(run["groups"]):
        if g["id"] == body.group_id:
            if body.take_index < 0 or body.take_index >= len(g["takes"]):
                raise HTTPException(400, "bad take index")
            await db.retake_runs.update_one({"id": run_id}, {"$set": {
                f"groups.{gi}.selected_index": body.take_index,
                f"groups.{gi}.applied": body.applied}})
            return {"ok": True}
    raise HTTPException(404, "group not found")


# ------------------------------------------------------------------ captions settings
@api.get("/projects/{project_id}/captions")
async def get_caption_settings(project_id: str):
    s = await db.caption_settings.find_one({"project_id": project_id}, {"_id": 0})
    return s or {"project_id": project_id, "enabled": False, "preset": "youtube"}


@api.put("/projects/{project_id}/captions")
async def put_caption_settings(project_id: str, body: CaptionSettings):
    await db.caption_settings.update_one(
        {"project_id": project_id},
        {"$set": {"enabled": body.enabled, "preset": body.preset, "project_id": project_id}},
        upsert=True)
    return {"project_id": project_id, "enabled": body.enabled, "preset": body.preset}


@api.get("/captions/presets")
async def caption_presets():
    return {k: {"label": v["label"]} for k, v in cap.CAPTION_PRESETS.items()}


# ------------------------------------------------------------------ b-roll agent
@api.post("/media/{media_id}/agents/broll-suggest")
async def run_broll(media_id: str):
    media = await get_media_or_404(media_id)
    job = await create_job(media["project_id"], "broll_suggest", media_id, "B-Roll Agent running")
    spawn(run_job(job["id"], lambda: job_broll_suggest(media, job["id"])))
    return {"job_id": job["id"]}


@api.get("/media/{media_id}/broll-suggestions")
async def get_broll_suggestions(media_id: str):
    run = await db.broll_runs.find_one({"media_id": media_id}, {"_id": 0}, sort=[("created_at", -1)])
    if not run:
        raise HTTPException(404, "no b-roll run yet")
    return run


@api.post("/broll-runs/{run_id}/place")
async def place_broll(run_id: str, body: PlaceSuggestion):
    run = await db.broll_runs.find_one({"id": run_id}, {"_id": 0})
    if not run:
        raise HTTPException(404, "run not found")
    sugg = next((s for s in run["suggestions"] if s["idx"] == body.suggestion_idx), None)
    if not sugg:
        raise HTTPException(404, "suggestion not found")
    broll = await db.media.find_one({"id": sugg["media_id"]}, {"_id": 0})
    duration = min(broll.get("duration", 5) if broll else 5,
                   max(2.0, sugg["end"] - sugg["start"]), 8.0)
    placement = {"id": nid(), "broll_media_id": sugg["media_id"], "start": sugg["start"],
                 "duration": round(duration, 2), "reason": sugg.get("reason", "")}
    await db.timelines.update_one(
        {"media_id": run["media_id"]},
        {"$push": {"placements": placement},
         "$set": {"project_id": run["project_id"], "media_id": run["media_id"]}},
        upsert=True)
    for i, s in enumerate(run["suggestions"]):
        if s["idx"] == body.suggestion_idx:
            await db.broll_runs.update_one({"id": run_id}, {"$set": {f"suggestions.{i}.placed": True}})
    return {"placement": placement}


@api.get("/media/{media_id}/timeline")
async def get_timeline(media_id: str):
    tl = await db.timelines.find_one({"media_id": media_id}, {"_id": 0})
    return tl or {"media_id": media_id, "placements": []}


@api.post("/media/{media_id}/timeline/remove-placement")
async def remove_placement(media_id: str, body: PlacementRemove):
    await db.timelines.update_one({"media_id": media_id},
                                  {"$pull": {"placements": {"id": body.placement_id}}})
    return {"ok": True}


# ------------------------------------------------------------------ exports
@api.post("/media/{media_id}/export")
async def start_export(media_id: str, req: ExportRequest):
    media = await get_media_or_404(media_id)
    if req.preset not in ("youtube", "vertical", "podcast", "srt", "vtt"):
        raise HTTPException(400, "unknown preset")
    export_id = nid()
    names = {"youtube": "YouTube 16:9", "vertical": "Vertical 9:16", "podcast": "Podcast MP3",
             "srt": "Captions SRT", "vtt": "Captions VTT"}
    exp = {"id": export_id, "project_id": media["project_id"], "media_id": media_id,
           "preset": req.preset, "label": names[req.preset], "burn_captions": req.burn_captions,
           "apply_cuts": req.apply_cuts, "status": "processing", "path": None, "size": 0,
           "created_at": now_iso()}
    await db.exports.insert_one({**exp})
    job = await create_job(media["project_id"], "export", media_id, f"Exporting {names[req.preset]}")
    await db.jobs.update_one({"id": job["id"]}, {"$set": {"export_id": export_id}})

    async def do():
        try:
            return await job_export(media, req, export_id, job["id"])
        except Exception:
            await db.exports.update_one({"id": export_id}, {"$set": {"status": "failed"}})
            raise

    spawn(run_job(job["id"], do))
    return {"job_id": job["id"], "export_id": export_id}


@api.get("/projects/{project_id}/exports")
async def list_exports(project_id: str):
    return await db.exports.find({"project_id": project_id}, {"_id": 0}).sort("created_at", -1).to_list(50)


@api.get("/exports/{export_id}/download")
async def download_export(export_id: str):
    exp = await db.exports.find_one({"id": export_id}, {"_id": 0})
    if not exp or exp["status"] != "completed" or not exp.get("path"):
        raise HTTPException(404, "export not ready")
    ext = Path(exp["path"]).suffix
    media_types = {".mp4": "video/mp4", ".mp3": "audio/mpeg", ".srt": "text/plain", ".vtt": "text/vtt"}
    return FileResponse(exp["path"], media_type=media_types.get(ext, "application/octet-stream"),
                        filename=f"frame_{exp['preset']}_{export_id[:8]}{ext}")


# ------------------------------------------------------------------ AI chat
@api.get("/projects/{project_id}/chat")
async def get_chat(project_id: str):
    return await db.chat_messages.find({"project_id": project_id}, {"_id": 0}).sort("created_at", 1).to_list(200)


@api.post("/projects/{project_id}/chat")
async def post_chat(project_id: str, body: ChatMessage):
    proj = await db.projects.find_one({"id": project_id}, {"_id": 0})
    if not proj:
        raise HTTPException(404, "project not found")
    media_id = body.media_id
    if not media_id:
        m = await db.media.find_one({"project_id": project_id, "kind": "main"}, {"_id": 0})
        media_id = m["id"] if m else None

    history = await db.chat_messages.find({"project_id": project_id}, {"_id": 0}).sort("created_at", -1).to_list(10)
    history.reverse()

    user_msg = {"id": nid(), "project_id": project_id, "role": "user",
                "content": body.message, "action": None, "created_at": now_iso()}
    await db.chat_messages.insert_one({**user_msg})

    media = await db.media.find_one({"id": media_id}, {"_id": 0}) if media_id else None
    broll_count = await db.media.count_documents({"project_id": project_id, "kind": "broll"})
    context = {
        "project_name": proj["name"],
        "has_main_video": bool(media),
        "video_duration": media["duration"] if media else 0,
        "transcribed": bool(media and media.get("transcribed")),
        "broll_clips_in_library": broll_count,
    }
    parsed = await agents.parse_chat_command(body.message, context, history)
    intent, params = parsed["intent"], parsed["params"]
    reply, action = parsed["reply"], {"intent": intent}

    try:
        if intent in ("run_silence", "run_retake", "run_broll_suggest", "export") and not media:
            reply = "Upload a main video first — then I can run agents on it."
            action = {"intent": "answer"}
        elif intent == "run_silence":
            job = await create_job(project_id, "silence", media_id, "Silence Agent running")
            spawn(run_job(job["id"], lambda: job_silence(media, SilenceParams(), job["id"])))
            action["job_id"] = job["id"]
        elif intent == "run_retake":
            job = await create_job(project_id, "retake", media_id, "Retake Agent running")
            spawn(run_job(job["id"], lambda: job_retake(media, job["id"])))
            action["job_id"] = job["id"]
        elif intent == "run_broll_suggest":
            job = await create_job(project_id, "broll_suggest", media_id, "B-Roll Agent running")
            spawn(run_job(job["id"], lambda: job_broll_suggest(media, job["id"])))
            action["job_id"] = job["id"]
        elif intent == "run_captions":
            preset = params.get("preset", "youtube")
            if preset not in cap.CAPTION_PRESETS:
                preset = "youtube"
            await db.caption_settings.update_one(
                {"project_id": project_id},
                {"$set": {"enabled": True, "preset": preset, "project_id": project_id}}, upsert=True)
            action["preset"] = preset
        elif intent == "export":
            preset = params.get("preset", "youtube")
            if preset not in ("youtube", "vertical", "podcast", "srt", "vtt"):
                preset = "youtube"
            req = ExportRequest(preset=preset, burn_captions=bool(params.get("burn_captions", False)),
                                apply_cuts=bool(params.get("apply_cuts", True)))
            res = await start_export(media_id, req)
            action["job_id"] = res["job_id"]
            action["export_id"] = res["export_id"]
        elif intent == "search":
            query = str(params.get("query", "")).lower().strip()
            tr = await db.transcripts.find_one({"media_id": media_id}, {"_id": 0}) if media_id else None
            matches = []
            if tr and query:
                words = tr["words"]
                qtokens = query.split()
                for i in range(len(words)):
                    window = " ".join(w["word"].lower().strip(".,!?") for w in words[i:i + len(qtokens)])
                    if query in window or window == " ".join(qtokens):
                        matches.append({"time": words[i]["start"],
                                        "text": " ".join(w["word"] for w in words[i:i + max(len(qtokens), 6)])})
                    if len(matches) >= 5:
                        break
            action["matches"] = matches
            if matches:
                reply = f"Found {len(matches)} match(es) for \"{params.get('query', '')}\". Click to jump."
            elif tr:
                reply = f"No matches for \"{params.get('query', '')}\" in the transcript."
            else:
                reply = "There's no transcript yet — upload and transcribe a video first."
    except HTTPException as he:
        reply = f"Couldn't do that: {he.detail}"
        action = {"intent": "answer"}
    except Exception as e:
        reply = f"Something went wrong: {str(e)[:150]}"
        action = {"intent": "answer"}

    assistant_msg = {"id": nid(), "project_id": project_id, "role": "assistant",
                     "content": reply, "action": action, "created_at": now_iso()}
    await db.chat_messages.insert_one({**assistant_msg})
    return {"user": user_msg, "assistant": assistant_msg}


# ------------------------------------------------------------------ wire up
app.include_router(api)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
