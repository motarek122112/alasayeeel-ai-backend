import base64, httpx
import voice
import tts_v7a as a
def gem_piece(model, piece):
    cfg = {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": a.GEM_VOICE}}}}
    body = {"contents": [{"parts": [{"text": a.STYLE + piece}]}], "generationConfig": cfg}
    r = httpx.post("https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % model, json=body, timeout=40, headers={"x-goog-api-key": a.GEM_KEY, "Content-Type": "application/json"})
    if r.status_code in (429, 500, 503):
        a.block(a.gblock, model, 60 if r.status_code == 429 else 20)
    if r.status_code != 200:
        raise RuntimeError("gemini tts %s %s" % (r.status_code, r.text[:120]))
    parts = (((r.json().get("candidates") or [{}])[0].get("content") or {}).get("parts")) or []
    inl = next((p["inlineData"] for p in parts if p.get("inlineData")), None)
    if not inl:
        raise RuntimeError("gemini tts empty")
    data = base64.b64decode(inl["data"])
    if "wav" in (inl.get("mimeType") or "").lower() or data[:4] == b"RIFF":
        return data
    return a.pcm_wav(data)
def gemini(text):
    pieces = voice._chunks(text, 420)
    last = None
    for m in a.GEM_MODELS:
        if a.blocked(a.gblock, m):
            continue
        try:
            return a.wav_join([gem_piece(m, p) for p in pieces]), m
        except Exception as e:
            last = e
            print("[tts] gemini failed", m, repr(e)[:160], flush=True)
    raise last or RuntimeError("gemini tts: all models blocked")
