"""LLM-powered agents for FRAME: silence classification, retake analysis,
b-roll tagging & matching, and chat command parsing. Uses Emergent LLM key."""
import json
import os
import re
import uuid

from emergentintegrations.llm.chat import LlmChat, UserMessage

MODEL_PROVIDER = "openai"
MODEL_NAME = "gpt-4.1-mini"


def _key():
    return os.environ.get("EMERGENT_LLM_KEY", "")


async def _ask(system, user_text, session_prefix="agent"):
    chat = LlmChat(api_key=_key(), session_id=f"{session_prefix}-{uuid.uuid4().hex[:8]}",
                   system_message=system).with_model(MODEL_PROVIDER, MODEL_NAME)
    return await chat.send_message(UserMessage(text=user_text))


def _parse_json(text):
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if not m:
        raise ValueError("no JSON found in LLM response")
    return json.loads(m.group())


def _context(words, t, before=True, n=8):
    if before:
        sel = [w["word"] for w in words if w["end"] <= t][-n:]
    else:
        sel = [w["word"] for w in words if w["start"] >= t][:n]
    return " ".join(sel)


async def classify_silences(intervals, words):
    """Classify silence intervals -> keep/remove/uncertain with confidence.
    Falls back to duration heuristic on LLM failure."""
    payload = [{
        "id": i, "start": iv["start"], "end": iv["end"], "duration": iv["duration"],
        "text_before": _context(words, iv["start"], True),
        "text_after": _context(words, iv["end"], False),
    } for i, iv in enumerate(intervals)]
    system = (
        "You are the Silence Agent of an AI video editor. Classify each detected silence interval in "
        "talking-head footage as: 'remove' (dead air / awkward gap, typically > 1.5s), "
        "'keep' (natural pause, end of thought, breathing room, typically < 1.2s), or 'uncertain'. "
        "Use the surrounding transcript context. Respond ONLY with valid JSON exactly like: "
        '{"intervals":[{"id":0,"label":"remove","confidence":0.95,"reason":"short explanation"}]}'
    )
    try:
        resp = await _ask(system, json.dumps({"silences": payload}), "silence")
        data = _parse_json(resp)
        results = {int(d["id"]): d for d in data.get("intervals", [])}
        out = []
        for i, iv in enumerate(intervals):
            d = results.get(i, {})
            label = d.get("label", "uncertain")
            if label not in ("remove", "keep", "uncertain"):
                label = "uncertain"
            out.append({**iv, "label": label,
                        "confidence": max(0.0, min(1.0, float(d.get("confidence", 0.5)))),
                        "reason": str(d.get("reason", ""))[:300],
                        "approved": label == "remove"})
        return out, None
    except Exception as e:
        out = []
        for iv in intervals:
            label = "remove" if iv["duration"] >= 1.5 else ("keep" if iv["duration"] < 1.0 else "uncertain")
            out.append({**iv, "label": label, "confidence": 0.7,
                        "reason": "Heuristic fallback (LLM unavailable): based on duration.",
                        "approved": label == "remove"})
        return out, str(e)


async def analyze_retakes(segments):
    """Find repeated takes among transcript segments and score them."""
    payload = [{"id": i, "start": s["start"], "end": s["end"], "text": s["text"]}
               for i, s in enumerate(segments)]
    system = (
        "You are the Retake Agent of an AI video editor. Given transcript segments with timestamps, "
        "identify REPEATED TAKES: places where the speaker says nearly the same content more than once "
        "(often after phrases like 'let me try that again'). Group them, and score each take 0-10 on "
        "clarity, energy, pacing. Pick the best take per group (usually the later, cleaner delivery). "
        "Do NOT include the filler line like 'let me try that again' itself as a take; it belongs to no group. "
        "If there are no retakes, return an empty groups array. Respond ONLY with valid JSON exactly like: "
        '{"groups":[{"topic":"intro line","takes":[{"segment_id":0,"start":0.0,"end":4.2,'
        '"text":"...","clarity":8,"energy":7,"pacing":8,"overall":7.7,"comment":"..."}],"best_index":1}]}'
    )
    resp = await _ask(system, json.dumps({"segments": payload}), "retake")
    data = _parse_json(resp)
    groups = []
    for gi, g in enumerate(data.get("groups", [])):
        takes = []
        for t in g.get("takes", []):
            takes.append({
                "segment_id": int(t.get("segment_id", -1)),
                "start": float(t.get("start", 0)), "end": float(t.get("end", 0)),
                "text": str(t.get("text", ""))[:500],
                "clarity": float(t.get("clarity", 5)), "energy": float(t.get("energy", 5)),
                "pacing": float(t.get("pacing", 5)), "overall": float(t.get("overall", 5)),
                "comment": str(t.get("comment", ""))[:300],
            })
        if len(takes) >= 2:
            bi = int(g.get("best_index", 0))
            bi = bi if 0 <= bi < len(takes) else 0
            groups.append({"id": gi, "topic": str(g.get("topic", f"Group {gi+1}"))[:200],
                           "takes": takes, "best_index": bi, "selected_index": bi, "applied": False})
    return groups


async def tag_broll(filename, duration):
    """Generate semantic tags for a b-roll clip from its filename."""
    system = (
        "You are the B-Roll Librarian of an AI video editor. Given a b-roll clip's filename and duration, "
        "infer 4-8 concise lowercase semantic tags describing its likely subject/content "
        "(e.g. 'city skyline', 'typing on laptop', 'nature'). Also write a one-line description. "
        'Respond ONLY with valid JSON: {"tags":["tag1","tag2"],"description":"..."}'
    )
    try:
        resp = await _ask(system, json.dumps({"filename": filename, "duration_seconds": duration}), "brolltag")
        data = _parse_json(resp)
        tags = [str(t)[:40] for t in data.get("tags", [])][:10]
        return tags, str(data.get("description", ""))[:300]
    except Exception:
        base = re.sub(r"[_\-.]+", " ", filename.rsplit(".", 1)[0]).strip().lower()
        return ([w for w in base.split() if len(w) > 2][:6] or ["b-roll"]), base


async def suggest_broll(segments, broll_items):
    """Match transcript segments to b-roll library items."""
    seg_payload = [{"id": i, "start": s["start"], "end": s["end"], "text": s["text"]}
                   for i, s in enumerate(segments)]
    lib_payload = [{"media_id": b["id"], "filename": b["filename"],
                    "tags": b.get("tags", []), "description": b.get("description", ""),
                    "duration": b.get("duration", 0)} for b in broll_items]
    system = (
        "You are the B-Roll Agent of an AI video editor. Match moments in the transcript to clips from "
        "the user's b-roll library based on semantic relevance. Only suggest matches with genuine topical "
        "relevance (score >= 0.5). At most one suggestion per transcript segment, up to 8 total. "
        "Respond ONLY with valid JSON: "
        '{"suggestions":[{"segment_id":0,"start":12.5,"end":16.0,"media_id":"...",'
        '"reason":"...","score":0.85}]}'
    )
    resp = await _ask(system, json.dumps({"transcript_segments": seg_payload, "broll_library": lib_payload}), "broll")
    data = _parse_json(resp)
    valid_ids = {b["id"] for b in broll_items}
    out = []
    for i, s in enumerate(data.get("suggestions", [])[:12]):
        if s.get("media_id") not in valid_ids:
            continue
        out.append({"idx": i, "segment_id": int(s.get("segment_id", -1)),
                    "start": float(s.get("start", 0)), "end": float(s.get("end", 0)),
                    "media_id": s["media_id"], "reason": str(s.get("reason", ""))[:300],
                    "score": max(0.0, min(1.0, float(s.get("score", 0.5)))), "placed": False})
    return out


CHAT_SYSTEM = (
    "You are FRAME's AI editing copilot inside an AI-native video editor. "
    "You can trigger real editing actions. Available intents:\n"
    "- run_silence: detect & classify silences for removal\n"
    "- run_retake: find repeated takes and score them\n"
    "- run_captions: enable captions; params.preset one of youtube|tiktok|documentary|minimal\n"
    "- run_broll_suggest: suggest b-roll placements from the library\n"
    "- export: params.preset one of youtube|vertical|podcast|srt|vtt, params.burn_captions bool, params.apply_cuts bool\n"
    "- search: params.query = phrase to find in transcript\n"
    "- answer: just reply conversationally (also for questions about the project)\n"
    "Choose exactly one intent per message. Respond ONLY with valid JSON: "
    '{"intent":"run_silence","params":{},"reply":"friendly short reply describing what you are doing"}'
)


async def parse_chat_command(message, project_context, history):
    hist_text = "\n".join(f"{h['role']}: {h['content'][:300]}" for h in history[-8:])
    user_text = json.dumps({
        "project_context": project_context,
        "recent_conversation": hist_text,
        "user_message": message,
    })
    try:
        resp = await _ask(CHAT_SYSTEM, user_text, "chat")
        data = _parse_json(resp)
        intent = data.get("intent", "answer")
        if intent not in ("run_silence", "run_retake", "run_captions", "run_broll_suggest",
                          "export", "search", "answer"):
            intent = "answer"
        return {"intent": intent, "params": data.get("params", {}) or {},
                "reply": str(data.get("reply", "On it."))[:1200]}
    except Exception as e:
        return {"intent": "answer", "params": {},
                "reply": f"I hit a snag processing that ({str(e)[:120]}). Try again or use the command palette (Cmd+K)."}
