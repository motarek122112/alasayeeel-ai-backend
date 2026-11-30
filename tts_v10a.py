import os, time, base64, httpx
class Quota(Exception):
    wait = 3600
def call(url, hdr, body, params=None):
    err = RuntimeError("no response")
    for i in range(3):
        try:
            r = httpx.post(url, json=body, headers=hdr, params=params, timeout=25)
        except Exception as e:
            err = e
            time.sleep(0.7)
            continue
        t = r.text[:300].lower()
        if r.status_code == 200:
            return r
        if r.status_code >= 500 or r.status_code == 408 or "concurrent" in t:
            err = RuntimeError("%s %s" % (r.status_code, t[:80]))
            time.sleep(0.9)
            continue
        if r.status_code in (402, 429) or "quota" in t:
            q = Quota(t[:80])
            q.wait = min(max(float(r.headers.get("retry-after", "3600") or 3600), 60), 3600) if r.status_code == 429 else 3600
            raise q
        raise RuntimeError("%s %s" % (r.status_code, t[:100]))
    raise err
def speechify(text, g):
    hdr = {"Authorization": "Bearer " + os.getenv("SPEECHIFY_API_KEY", "")}
    body = {"input": text, "voice_id": os.getenv("SPEECHIFY_VOICE_" + g[0].upper(), ""), "model": "simba-3.5", "language": os.getenv("SPEECHIFY_LANG", "ar-AE"), "audio_format": "wav"}
    return base64.b64decode(call("https://api.speechify.ai/v1/audio/speech", hdr, body).json()["audio_data"])
