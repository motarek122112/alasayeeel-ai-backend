import os, time, base64, httpx
used = {}
def ok(name, n, cap):
    d = time.strftime("%Y%m%d", time.gmtime())
    if used.get(name, ["", 0])[0] != d:
        used[name] = [d, 0]
    return used[name][1] + n <= cap
def spend(name, n):
    ok(name, 0, 0)
    used[name][1] += n
def post(url, hdr, body, params=None):
    r = httpx.post(url, json=body, headers=hdr, params=params, timeout=30)
    if r.status_code != 200:
        raise RuntimeError("%s %s %s" % (url[8:30], r.status_code, r.text[:120]))
    return r
def speechify(text, g):
    hdr = {"Authorization": "Bearer " + os.getenv("SPEECHIFY_API_KEY", "")}
    body = {"input": text, "voice_id": os.getenv("SPEECHIFY_VOICE_" + g[0].upper(), ""), "model": "simba-3.5", "language": os.getenv("SPEECHIFY_LANG", "ar-AE"), "audio_format": "wav"}
    return base64.b64decode(post("https://api.speechify.ai/v1/audio/speech", hdr, body).json()["audio_data"])
async def orph(text, g):
    import asyncio, voice, tts_v7a as a, tts_v7b as b
    if voice.TTS_ENGINE != "orpheus" or not a.KEYS:
        return b"", ""
    try:
        v = voice.ORPHEUS_VOICES[g]
        return await asyncio.wait_for(b.orpheus(text, v), timeout=18), "orpheus-" + v
    except Exception as e:
        print("[tts] orpheus", repr(e)[:90], flush=True)
        return b"", ""
