import os, httpx
import tts_v10a as p
IDS = {"female": 173866, "male": 173867}
def camb(text, g):
    hdr = {"x-api-key": os.getenv("CAMB_API_KEY", "")}
    vid = int(os.getenv("CAMB_VOICE_" + g[0].upper(), IDS[g]))
    body = {"text": text, "language": "ar-ae", "voice_id": vid, "speech_model": "mars-8.1-flash-beta", "output_configuration": {"format": "wav"}}
    try:
        r = httpx.post("https://client.camb.ai/apis/tts-stream", json=body, headers=hdr, timeout=12)
    except Exception as e:
        q = p.Quota("slow " + repr(e)[:50])
        q.wait = 90
        raise q
    if r.status_code == 200:
        return r.content
    q = p.Quota(str(r.status_code) + " " + r.text[:60])
    q.wait = 3600 if r.status_code in (401, 402, 403, 429) else 60
    raise q
