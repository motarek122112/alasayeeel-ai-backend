import asyncio, hashlib, re
from collections import OrderedDict
from fastapi.responses import JSONResponse, Response
import voice
import tts_v7a as a, tts_v7c as c, tts_v8a as q, tts_v10b as n, tts_v10c
cache = OrderedDict()
async def tts(p: voice.TTSPayload):
    text = voice.clean_for_speech(p.text)
    if not text:
        return JSONResponse({"error": "empty"}, status_code=400)
    ar = bool(re.search("[" + chr(1536) + "-" + chr(1791) + "]", text))
    g = p.gender if p.gender == "male" else "female"
    if ar and p.dialect:
        text = await asyncio.to_thread(voice._dialectize, text)
    key = g + "|" + hashlib.sha1(text.encode()).hexdigest()
    if key in cache:
        audio, tag = cache[key]
    else:
        audio, tag = b"", ""
        if not audio:
            audio, tag = await asyncio.to_thread(n.run, text, g)
        if ar and not audio:
            audio, tag = await q.orph(text, g)
        if not audio and a.GEM_KEY:
            try:
                audio, m = await asyncio.wait_for(asyncio.to_thread(c.gemini, text), timeout=55)
                tag = "gemini-" + m
            except Exception as e:
                print("[tts] gem", repr(e)[:90], flush=True)
        if not audio:
            return JSONResponse({"error": "tts_unavailable"}, status_code=503)
        cache[key] = (audio, tag)
        if len(cache) > 150:
            cache.popitem(last=False)
    h = {"X-Voice": tag, "Access-Control-Expose-Headers": "X-Voice"}
    return Response(audio, media_type="audio/wav", headers=h)
def install(app):
    app.add_api_route("/api/tts", tts, methods=["POST"])
    app.router.routes.insert(0, app.router.routes.pop())
