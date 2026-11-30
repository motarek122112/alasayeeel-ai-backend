import os
import tts_v10a as p
VOICES = {"female": "01a1f524-aee2-7e2e-9a31-046fa34cc625", "male": "01a1f524-16b2-7f18-9250-03de3b78bc30"}
def nabrah(text, g):
    hdr = {"X-API-Key": os.getenv("NABRAH_API_KEY", "")}
    vid = os.getenv("NABRAH_VOICE_" + g[0].upper(), VOICES[g])
    body = {"model": "nabrah_tts_v2", "input": text, "voice": vid, "response_format": "wav", "stream": False}
    try:
        return p.call("https://api.nabrah.ai/api/ext/tts/generations", hdr, body).content
    except RuntimeError as e:
        if "credit" in str(e).lower() or " 403" in str(e):
            raise p.Quota(str(e))
        raise
