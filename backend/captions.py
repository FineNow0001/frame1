"""Caption block building, SRT/VTT rendering and style presets."""

CAPTION_PRESETS = {
    "youtube": {
        "label": "YouTube",
        "max_words": 6,
        "max_span": 3.5,
        "uppercase": False,
        "burn_style": "FontSize=20,PrimaryColour=&H00FFFFFF,OutlineColour=&H80000000,Outline=2,Bold=0",
    },
    "tiktok": {
        "label": "TikTok",
        "max_words": 4,
        "max_span": 2.2,
        "uppercase": True,
        "burn_style": "FontSize=26,PrimaryColour=&H00FFFFFF,OutlineColour=&HA0000000,Outline=3,Bold=1",
    },
    "documentary": {
        "label": "Documentary",
        "max_words": 8,
        "max_span": 4.5,
        "uppercase": False,
        "burn_style": "FontSize=18,PrimaryColour=&H00E8E8E8,OutlineColour=&H90000000,Outline=1,Bold=0",
    },
    "minimal": {
        "label": "Minimal",
        "max_words": 5,
        "max_span": 3.0,
        "uppercase": False,
        "burn_style": "FontSize=16,PrimaryColour=&H00FFFFFF,OutlineColour=&H70000000,Outline=1,Bold=0",
    },
}


def build_caption_blocks(words, preset="youtube"):
    cfg = CAPTION_PRESETS.get(preset, CAPTION_PRESETS["youtube"])
    blocks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= cfg["max_words"] or (len(cur) > 1 and w["end"] - cur[0]["start"] > cfg["max_span"]):
            blocks.append(cur)
            cur = []
    if cur:
        blocks.append(cur)
    out = []
    for b in blocks:
        text = " ".join(w["word"] for w in b)
        if cfg["uppercase"]:
            text = text.upper()
        out.append({"start": b[0]["start"], "end": b[-1]["end"], "text": text,
                    "words": [{"word": (w["word"].upper() if cfg["uppercase"] else w["word"]),
                               "start": w["start"], "end": w["end"]} for w in b]})
    return out


def _fmt(t, sep=","):
    h = int(t // 3600)
    m = int(t % 3600 // 60)
    s = int(t % 60)
    ms = int((t % 1) * 1000)
    return f"{h:02}:{m:02}:{s:02}{sep}{ms:03}"


def blocks_to_srt(blocks):
    lines = []
    for i, b in enumerate(blocks, 1):
        lines += [str(i), f"{_fmt(b['start'])} --> {_fmt(b['end'])}", b["text"], ""]
    return "\n".join(lines)


def blocks_to_vtt(blocks):
    lines = ["WEBVTT", ""]
    for b in blocks:
        lines += [f"{_fmt(b['start'], '.')} --> {_fmt(b['end'], '.')}", b["text"], ""]
    return "\n".join(lines)
