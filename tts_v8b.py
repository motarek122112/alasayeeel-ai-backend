import os
import tts_v7a as a
import tts_v8a as p
DEF = {"female": "Xb7hH8MSUJpSbSDYk0k2", "male": "onwK4e9ZLuTAKqWW03F9"}
def eleven(text, g):
    hdr = {"xi-api-key": os.getenv("ELEVENLABS_API_KEY", "")}
    vid = os.getenv("ELEVENLABS_VOICE_" + g[0].upper(), DEF[g])
    body = {"text": text, "model_id": "eleven_flash_v2_5", "language_code": "ar"}
    r = p.post("https://api.elevenlabs.io/v1/text-to-speech/" + vid, hdr, body, {"output_format": "pcm_24000"})
    return a.pcm_wav(r.content)
CHAIN = [("speechify", "SPEECHIFY_API_KEY", 11000, p.speechify), ("eleven", "ELEVENLABS_API_KEY", 600, eleven)]
def run(text, g):
    for name, env, cap, fn in CHAIN:
        cap = int(os.getenv(name.upper() + "_DAILY_CHARS", cap))
        if not os.getenv(env) or a.blocked(a.kblock, name) or not p.ok(name, len(text), cap):
            continue
        try:
            audio = fn(text, g)
            p.spend(name, len(text))
            return audio, name
        except Exception as e:
            a.block(a.kblock, name, 120)
            print("[tts] fail", name, repr(e)[:160], flush=True)
    return b"", ""
