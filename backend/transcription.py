"""faster-whisper transcription wrapper (CPU, lazy-loaded model)."""
import threading

_model = None
_lock = threading.Lock()


def get_model():
    global _model
    with _lock:
        if _model is None:
            from faster_whisper import WhisperModel
            _model = WhisperModel("base", device="cpu", compute_type="int8")
    return _model


def transcribe_wav(wav_path, duration, progress_cb=None):
    """Transcribe with word timestamps. progress_cb(fraction) called per segment."""
    model = get_model()
    segments, info = model.transcribe(str(wav_path), word_timestamps=True)
    words, seg_list = [], []
    for seg in segments:
        seg_list.append({"start": round(seg.start, 3), "end": round(seg.end, 3), "text": seg.text.strip()})
        for w in (seg.words or []):
            words.append({"word": w.word.strip(), "start": round(w.start, 3), "end": round(w.end, 3)})
        if progress_cb and duration:
            try:
                progress_cb(min(0.95, seg.end / duration))
            except Exception:
                pass
    return {"language": info.language, "words": words, "segments": seg_list}
