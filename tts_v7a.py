import io, os, wave, time
import voice
KEYS = []
for _k in [voice.TTS_KEY] + [x.strip() for x in os.getenv("GROQ_TTS_KEYS", "").split(",")]:
    if _k and _k not in KEYS:
        KEYS.append(_k)
GEM_KEY = voice.GEMINI_KEY
GEM_VOICE = os.getenv("GEMINI_TTS_VOICE", "Kore")
GEM_MODELS = [m.strip() for m in os.getenv("GEMINI_TTS_MODELS", "gemini-3.8-flash-tts,gemini-3.8-flash-lite-tts,gemini-3.1-flash-tts-preview,gemini-2.5-flash-preview-tts").split(",") if m.strip()]
STYLE = "Style: warm, natural, friendly human voice, Qatari Gulf Arabic accent." + chr(10) * 2 + "Transcript:" + chr(10)
kblock = {}
gblock = {}
def blocked(d, k):
    return d.get(k, 0) > time.time()
def block(d, k, secs):
    d[k] = time.time() + secs
def wav_join(wavs):
    if len(wavs) == 1:
        return wavs[0]
    out = io.BytesIO()
    w = None
    for b in wavs:
        with wave.open(io.BytesIO(b)) as r:
            if w is None:
                w = wave.open(out, "wb")
                w.setparams(r.getparams())
            w.writeframes(r.readframes(r.getnframes()))
    w.close()
    return out.getvalue()
def pcm_wav(data):
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(data)
    return out.getvalue()
