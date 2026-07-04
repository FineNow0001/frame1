"""FFmpeg helpers for FRAME: probing, thumbnails, waveform peaks, silence detect, exports."""
import array
import re
import subprocess
from pathlib import Path


def run_cmd(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {' '.join(str(c) for c in cmd)}\n{p.stderr[-1500:]}")
    return p


def probe(path):
    """Return dict with duration, width, height, has_audio."""
    p = run_cmd(["ffprobe", "-v", "error", "-show_entries",
                 "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)])
    duration = float(p.stdout.strip() or 0)
    width = height = 0
    try:
        p2 = run_cmd(["ffprobe", "-v", "error", "-select_streams", "v:0",
                      "-show_entries", "stream=width,height", "-of", "csv=s=x:p=0", str(path)])
        parts = p2.stdout.strip().split("\n")[0].split("x")
        if len(parts) == 2:
            width, height = int(parts[0]), int(parts[1])
    except Exception:
        pass
    has_audio = False
    try:
        p3 = run_cmd(["ffprobe", "-v", "error", "-select_streams", "a:0",
                      "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(path)])
        has_audio = "audio" in p3.stdout
    except Exception:
        pass
    return {"duration": duration, "width": width, "height": height, "has_audio": has_audio}


def make_thumbnail(video_path, out_path, at=1.0):
    run_cmd(["ffmpeg", "-y", "-ss", str(at), "-i", str(video_path),
             "-vframes", "1", "-vf", "scale=480:-2", str(out_path)])


def extract_wav16k(video_path, out_path):
    run_cmd(["ffmpeg", "-y", "-i", str(video_path), "-ar", "16000", "-ac", "1", str(out_path)])


def waveform_peaks(video_path, num_buckets=280):
    """Decode audio to mono 8k s16le and compute normalized peak buckets."""
    p = subprocess.run(["ffmpeg", "-i", str(video_path), "-ac", "1", "-ar", "8000",
                        "-f", "s16le", "-"], capture_output=True)
    raw = p.stdout
    if not raw:
        return []
    samples = array.array("h")
    samples.frombytes(raw[: (len(raw) // 2) * 2])
    n = len(samples)
    if n == 0:
        return []
    bucket = max(1, n // num_buckets)
    peaks = []
    for i in range(0, n, bucket):
        chunk = samples[i:i + bucket]
        peak = max(abs(s) for s in chunk) / 32768.0
        peaks.append(round(peak, 3))
    return peaks[:num_buckets]


def detect_silences(video_path, noise_db=-35, min_dur=0.8):
    p = subprocess.run(["ffmpeg", "-i", str(video_path), "-af",
                        f"silencedetect=noise={noise_db}dB:d={min_dur}", "-f", "null", "-"],
                       capture_output=True, text=True)
    out = p.stderr
    starts = [float(m) for m in re.findall(r"silence_start:\s*([\d.]+)", out)]
    ends = [(float(a), float(b)) for a, b in
            re.findall(r"silence_end:\s*([\d.]+)\s*\|\s*silence_duration:\s*([\d.]+)", out)]
    intervals = []
    for i, s in enumerate(starts):
        if i < len(ends):
            e, d = ends[i]
            intervals.append({"start": round(s, 3), "end": round(e, 3), "duration": round(d, 3)})
    return intervals


def compute_keep_segments(total_duration, remove_ranges, pad=0.15):
    """Invert remove ranges into keep segments with padding."""
    cleaned = []
    for s, e in sorted(remove_ranges):
        s2, e2 = max(0, s + pad), min(total_duration, e - pad)
        if e2 - s2 > 0.05:
            cleaned.append((s2, e2))
    keeps, pos = [], 0.0
    for s, e in cleaned:
        if s > pos + 0.02:
            keeps.append((pos, s))
        pos = max(pos, e)
    if pos < total_duration - 0.02:
        keeps.append((pos, total_duration))
    return keeps or [(0.0, total_duration)]


def _select_expr(keeps):
    return "+".join(f"between(t,{s:.3f},{e:.3f})" for s, e in keeps)


def export_video(src, dst, keeps=None, srt_path=None, srt_style=None, vertical=False):
    """Re-encode with optional cut filter, subtitle burn-in and vertical crop."""
    vf_parts, af_parts = [], []
    if keeps:
        expr = _select_expr(keeps)
        vf_parts.append(f"select='{expr}',setpts=N/FRAME_RATE/TB")
        af_parts.append(f"aselect='{expr}',asetpts=N/SR/TB")
    if vertical:
        vf_parts.append("crop=min(iw\\,ih*9/16):ih,scale=1080:1920")
    else:
        vf_parts.append("scale=1920:1080:force_original_aspect_ratio=decrease:force_divisible_by=2")
    if srt_path:
        style = srt_style or "FontSize=20,PrimaryColour=&H00FFFFFF,OutlineColour=&H80000000,Outline=2"
        srt_escaped = str(srt_path).replace(":", "\\:").replace("'", "\\'")
        vf_parts.append(f"subtitles='{srt_escaped}':force_style='{style}'")
    cmd = ["ffmpeg", "-y", "-i", str(src), "-vf", ",".join(vf_parts)]
    if af_parts:
        cmd += ["-af", ",".join(af_parts)]
    cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-c:a", "aac", "-b:a", "160k", str(dst)]
    run_cmd(cmd)


def export_audio_mp3(src, dst, keeps=None):
    cmd = ["ffmpeg", "-y", "-i", str(src)]
    if keeps:
        expr = _select_expr(keeps)
        cmd += ["-af", f"aselect='{expr}',asetpts=N/SR/TB"]
    cmd += ["-vn", "-c:a", "libmp3lame", "-b:a", "160k", str(dst)]
    run_cmd(cmd)


def generate_sample_video(work_dir, phrases_and_gaps, out_path):
    """Create a synthetic talking-head demo video from gTTS phrases and silence gaps.
    phrases_and_gaps: list of ("speech", text) or ("gap", seconds)."""
    from gtts import gTTS
    work = Path(work_dir)
    work.mkdir(parents=True, exist_ok=True)
    parts = []
    for i, (kind, val) in enumerate(phrases_and_gaps):
        if kind == "speech":
            mp3 = work / f"s_{i}.mp3"
            gTTS(text=val, lang="en").save(str(mp3))
            wav = work / f"s_{i}.wav"
            run_cmd(["ffmpeg", "-y", "-i", str(mp3), "-ar", "44100", "-ac", "1", str(wav)])
            parts.append(wav)
        else:
            wav = work / f"g_{i}.wav"
            run_cmd(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                     "-t", str(val), str(wav)])
            parts.append(wav)
    concat = work / "concat.txt"
    concat.write_text("\n".join(f"file '{p}'" for p in parts))
    full = work / "full.wav"
    run_cmd(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(concat), "-c", "pcm_s16le", str(full)])
    dur = probe(full)["duration"]
    run_cmd(["ffmpeg", "-y",
             "-f", "lavfi", "-i", f"color=c=0x0e1a2b:s=1280x720:d={dur:.2f}:r=25",
             "-f", "lavfi", "-i", f"gradients=s=1280x720:d={dur:.2f}:c0=0x10243f:c1=0x0a1526:speed=0.02",
             "-i", str(full),
             "-filter_complex", "[1:v]format=yuv420p[bg];[bg]drawtext=text='FRAME DEMO FOOTAGE':fontcolor=white@0.35:fontsize=54:x=(w-text_w)/2:y=(h-text_h)/2[v]",
             "-map", "[v]", "-map", "2:a",
             "-c:v", "libx264", "-preset", "veryfast", "-c:a", "aac", "-shortest", str(out_path)])
    return probe(out_path)
