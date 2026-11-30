import os
import tts_v7a as a
import tts_v8a as w
import tts_v10a as p
DEF = {"female": "Xb7hH8MSUJpSbSDYk0k2", "male": "onwK4e9ZLuTAKqWW03F9"}
def eleven(text, g):
    hdr = {"xi-api-key": os.getenv("ELEVENLABS_API_KEY", "")}
    vid = os.getenv("ELEVENLABS_VOICE_" + g[0].upper(), DEF[g])
    body = {"text": text, "model_id": "eleven_flash_v2_5", "language_code": "ar"}
    r = p.call("https://api.elevenlabs.io/v1/text-to-speech/" + vid, hdr, body, {"output_format": "pcm_24000"})
    return a.pcm_wav(r.content)
CHAIN = [("eleven", "ELEVENLABS_API_KEY", eleven), ("speechify", "SPEECHIFY_API_KEY", p.speechify)]
def run(text, g):
    for name, env, fn in CHAIN:
        if not os.getenv(env) or a.blocked(a.kblock, name):
            continue
        try:
            return fn(text, g), name
        except p.Quota as e:
            a.block(a.kblock, name, e.wait)
            print("[tts] quota", name, flush=True)
        except Exception as e:
            a.block(a.kblock, name, 30)
            print("[tts] fail", name, repr(e)[:120], flush=True)
    return b"", ""
