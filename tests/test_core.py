"""
FRAME Core POC — single script proving the entire core pipeline:
1. Generate synthetic talking-head test video (gTTS speech + silence gaps, stitched via FFmpeg)
2. faster-whisper CPU word-level transcription
3. FFmpeg silencedetect -> parsed silence intervals
4. LLM (Emergent key) pause classification -> strict JSON keep/remove/uncertain
5. Captions: word timestamps -> SRT + VTT
6. Exports: cut+concat rough cut, SRT burn-in, 9:16 vertical crop, MP3 audio

Run: cd /app/tests && python test_core.py
"""
import asyncio
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv("/app/backend/.env")

WORK = Path("/app/tests/poc_work")
WORK.mkdir(parents=True, exist_ok=True)

RESULTS = {}


def run(cmd, **kw):
    """Run a command, raise with stderr on failure."""
    p = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if p.returncode != 0:
        raise RuntimeError(f"CMD FAILED: {' '.join(cmd)}\nSTDERR: {p.stderr[-2000:]}")
    return p


def probe_duration(path):
    p = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(path)])
    return float(p.stdout.strip())


# ---------------------------------------------------------------- STEP 1
def step1_generate_test_video():
    """gTTS speech segments + silences -> single MP4 with color video track."""
    from gtts import gTTS

    phrases = [
        "Welcome back to the channel, today we are talking about artificial intelligence.",
        "AI video editing saves creators hours of tedious manual work every single week.",
        "Let's dive into the demo and see the silence agent in action right now.",
    ]
    seg_files = []
    for i, ph in enumerate(phrases):
        mp3 = WORK / f"speech_{i}.mp3"
        gTTS(text=ph, lang="en").save(str(mp3))
        wav = WORK / f"speech_{i}.wav"
        run(["ffmpeg", "-y", "-i", str(mp3), "-ar", "44100", "-ac", "1", str(wav)])
        seg_files.append(wav)

    # silence gaps: 2.5s and 3.5s (should be removed), plus a short 0.6s natural pause style gap at end
    sil_a = WORK / "sil_a.wav"
    sil_b = WORK / "sil_b.wav"
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "2.5", str(sil_a)])
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", "3.5", str(sil_b)])

    concat_list = WORK / "concat.txt"
    order = [seg_files[0], sil_a, seg_files[1], sil_b, seg_files[2]]
    concat_list.write_text("\n".join(f"file '{f}'" for f in order))
    full_audio = WORK / "full_audio.wav"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat_list),
         "-c", "pcm_s16le", str(full_audio)])

    dur = probe_duration(full_audio)
    test_video = WORK / "test_video.mp4"
    run(["ffmpeg", "-y", "-f", "lavfi", "-i", f"color=c=0x1a2744:s=1280x720:d={dur:.2f}:r=25",
         "-i", str(full_audio), "-c:v", "libx264", "-preset", "ultrafast",
         "-c:a", "aac", "-shortest", str(test_video)])

    vdur = probe_duration(test_video)
    assert vdur > 10, f"video too short: {vdur}"
    RESULTS["step1"] = {"video": str(test_video), "duration": vdur}
    print(f"STEP 1 PASS - test video {vdur:.1f}s at {test_video}")
    return test_video


# ---------------------------------------------------------------- STEP 2
def step2_transcribe(video):
    """faster-whisper CPU word-level transcription."""
    from faster_whisper import WhisperModel

    wav16 = WORK / "audio16k.wav"
    run(["ffmpeg", "-y", "-i", str(video), "-ar", "16000", "-ac", "1", str(wav16)])

    model = WhisperModel("base", device="cpu", compute_type="int8")
    segments, info = model.transcribe(str(wav16), word_timestamps=True, language="en")

    words = []
    seg_list = []
    for seg in segments:
        seg_list.append({"start": seg.start, "end": seg.end, "text": seg.text})
        for w in (seg.words or []):
            words.append({"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)})

    assert len(words) >= 20, f"too few words: {len(words)}"
    assert all("start" in w and "end" in w for w in words)
    transcript = {"language": info.language, "words": words, "segments": seg_list}
    (WORK / "transcript.json").write_text(json.dumps(transcript, indent=2))
    RESULTS["step2"] = {"num_words": len(words), "first_words": [w["word"] for w in words[:5]]}
    print(f"STEP 2 PASS - {len(words)} words, first: {' '.join(w['word'] for w in words[:6])}")
    return transcript


# ---------------------------------------------------------------- STEP 3
def step3_silence_detect(video):
    """FFmpeg silencedetect parse."""
    p = subprocess.run(
        ["ffmpeg", "-i", str(video), "-af", "silencedetect=noise=-35dB:d=0.8",
         "-f", "null", "-"], capture_output=True, text=True)
    out = p.stderr
    starts = [float(m) for m in re.findall(r"silence_start:\s*([\d.]+)", out)]
    ends = [(float(m1), float(m2)) for m1, m2 in re.findall(r"silence_end:\s*([\d.]+)\s*\|\s*silence_duration:\s*([\d.]+)", out)]
    intervals = []
    for i, s in enumerate(starts):
        if i < len(ends):
            e, d = ends[i]
            intervals.append({"start": round(s, 3), "end": round(e, 3), "duration": round(d, 3)})
    assert len(intervals) >= 2, f"expected >=2 silences, got {intervals}"
    RESULTS["step3"] = {"intervals": intervals}
    print(f"STEP 3 PASS - {len(intervals)} silence intervals: {intervals}")
    return intervals


# ---------------------------------------------------------------- STEP 4
async def step4_llm_classify(intervals, transcript):
    """LLM classifies each silence: keep / remove / uncertain with confidence, strict JSON."""
    from emergentintegrations.llm.chat import LlmChat, UserMessage

    key = os.environ.get("EMERGENT_LLM_KEY")
    assert key, "EMERGENT_LLM_KEY missing"

    words = transcript["words"]

    def ctx(t, before=True):
        if before:
            sel = [w["word"] for w in words if w["end"] <= t][-8:]
        else:
            sel = [w["word"] for w in words if w["start"] >= t][:8]
        return " ".join(sel)

    payload = []
    for i, iv in enumerate(intervals):
        payload.append({
            "id": i, "start": iv["start"], "end": iv["end"], "duration": iv["duration"],
            "text_before": ctx(iv["start"], True), "text_after": ctx(iv["end"], False),
        })

    chat = LlmChat(
        api_key=key, session_id="poc-silence",
        system_message=(
            "You are the Silence Agent of a video editor. Classify each silence interval as "
            "'remove' (dead air, awkward gap), 'keep' (natural pause, end of thought under 1s), "
            "or 'uncertain'. Silences longer than 1.5s in talking-head footage are almost always 'remove'. "
            "Respond ONLY with valid JSON: {\"intervals\":[{\"id\":0,\"label\":\"remove\",\"confidence\":0.95,\"reason\":\"...\"}]}"
        ),
    ).with_model("openai", "gpt-4.1-mini")

    resp = await chat.send_message(UserMessage(text=json.dumps({"silences": payload})))
    m = re.search(r"\{.*\}", resp, re.DOTALL)
    assert m, f"no JSON in LLM response: {resp[:300]}"
    data = json.loads(m.group())
    assert "intervals" in data and len(data["intervals"]) == len(intervals)
    for item in data["intervals"]:
        assert item["label"] in ("remove", "keep", "uncertain")
        assert 0 <= float(item["confidence"]) <= 1
    RESULTS["step4"] = data
    print(f"STEP 4 PASS - LLM classified: {[(d['id'], d['label'], d['confidence']) for d in data['intervals']]}")
    return data


# ---------------------------------------------------------------- STEP 5
def step5_captions(transcript):
    """Word timestamps -> SRT + VTT caption blocks (max ~5 words per block)."""
    words = transcript["words"]
    blocks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= 5 or (len(cur) > 1 and w["end"] - cur[0]["start"] > 3.0):
            blocks.append(cur)
            cur = []
    if cur:
        blocks.append(cur)

    def fmt(t, sep=","):
        h = int(t // 3600)
        m = int(t % 3600 // 60)
        s = int(t % 60)
        ms = int((t % 1) * 1000)
        return f"{h:02}:{m:02}:{s:02}{sep}{ms:03}"

    srt_lines, vtt_lines = [], ["WEBVTT", ""]
    for i, b in enumerate(blocks, 1):
        text = " ".join(w["word"] for w in b)
        srt_lines += [str(i), f"{fmt(b[0]['start'])} --> {fmt(b[-1]['end'])}", text, ""]
        vtt_lines += [f"{fmt(b[0]['start'], '.')} --> {fmt(b[-1]['end'], '.')}", text, ""]

    srt_path = WORK / "captions.srt"
    vtt_path = WORK / "captions.vtt"
    srt_path.write_text("\n".join(srt_lines))
    vtt_path.write_text("\n".join(vtt_lines))
    assert srt_path.stat().st_size > 50 and vtt_path.stat().st_size > 50
    RESULTS["step5"] = {"blocks": len(blocks)}
    print(f"STEP 5 PASS - {len(blocks)} caption blocks -> SRT + VTT")
    return srt_path


# ---------------------------------------------------------------- STEP 6
def step6_exports(video, intervals, classifications, srt_path):
    """Rough cut (remove silences), SRT burn-in, 9:16 crop, MP3."""
    total = probe_duration(video)
    removes = []
    for c in classifications["intervals"]:
        if c["label"] == "remove":
            iv = intervals[c["id"]]
            # keep small padding so cuts are not jarring
            removes.append((max(0, iv["start"] + 0.15), min(total, iv["end"] - 0.15)))
    removes.sort()
    keeps, pos = [], 0.0
    for s, e in removes:
        if s > pos:
            keeps.append((pos, s))
        pos = max(pos, e)
    if pos < total:
        keeps.append((pos, total))
    assert keeps, "no keep segments"

    # rough cut via select/aselect filters
    expr = "+".join(f"between(t,{s:.3f},{e:.3f})" for s, e in keeps)
    rough = WORK / "rough_cut.mp4"
    run(["ffmpeg", "-y", "-i", str(video),
         "-vf", f"select='{expr}',setpts=N/FRAME_RATE/TB",
         "-af", f"aselect='{expr}',asetpts=N/SR/TB",
         "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "aac", str(rough)])
    rdur = probe_duration(rough)
    assert rdur < total - 2, f"rough cut not shorter: {rdur} vs {total}"

    # burn-in captions
    burned = WORK / "burned.mp4"
    run(["ffmpeg", "-y", "-i", str(video),
         "-vf", f"subtitles={srt_path}:force_style='FontSize=22,PrimaryColour=&H00FFFFFF,OutlineColour=&H80000000,Outline=2'",
         "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "copy", str(burned)])
    assert probe_duration(burned) > 10

    # vertical 9:16
    vertical = WORK / "vertical.mp4"
    run(["ffmpeg", "-y", "-i", str(video),
         "-vf", "crop=ih*9/16:ih,scale=1080:1920",
         "-c:v", "libx264", "-preset", "ultrafast", "-c:a", "copy", str(vertical)])
    p = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=width,height", "-of", "csv=s=x:p=0", str(vertical)])
    assert p.stdout.strip() == "1080x1920", f"bad vertical dims: {p.stdout}"

    # mp3
    mp3 = WORK / "podcast.mp3"
    run(["ffmpeg", "-y", "-i", str(rough), "-vn", "-c:a", "libmp3lame", "-b:a", "128k", str(mp3)])
    assert mp3.stat().st_size > 10000

    RESULTS["step6"] = {"original": total, "rough_cut": rdur,
                        "removed_seconds": round(total - rdur, 2),
                        "vertical": "1080x1920", "mp3_bytes": mp3.stat().st_size}
    print(f"STEP 6 PASS - rough cut {rdur:.1f}s (was {total:.1f}s), burned captions, vertical 1080x1920, MP3 ok")


# ---------------------------------------------------------------- MAIN
async def main():
    print("=" * 60)
    print("FRAME CORE POC")
    print("=" * 60)
    video = step1_generate_test_video()
    transcript = step2_transcribe(video)
    intervals = step3_silence_detect(video)
    classifications = await step4_llm_classify(intervals, transcript)
    srt = step5_captions(transcript)
    step6_exports(video, intervals, classifications, srt)
    (WORK / "poc_results.json").write_text(json.dumps(RESULTS, indent=2))
    print("=" * 60)
    print("ALL POC STEPS PASSED")
    print("=" * 60)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:
        print(f"\nPOC FAILED: {e}")
        sys.exit(1)
