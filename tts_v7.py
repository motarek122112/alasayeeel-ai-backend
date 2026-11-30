import asyncio, hashlib, re
from collections import OrderedDict
from fastapi.responses import JSONResponse, Response
import voice
import tts_v7a as a
import tts_v7b as b
import tts_v7c as c
cache = OrderedDict()
async def tts(p: voice.TTSPayload):
    text = voice.clean_for_speech(p.text)
    if not text:
        return JSONResponse({"error": "empty"}, status_code=400)
    ar = bool(re.search("[" + chr(1536) + "-" + chr(1791) + "]", text))
    g = "male" if p.gender == "male" else "female"
    if ar and p.dialect:
        text = await asyncio.to_thread(voice._dialectize, text)
    key = g + "|" + hashlib.sha1(text.encode()).hexdigest()
    if key in cache:
        audio, tag = cache[key]
    else:
        audio, tag = b"", ""
        if ar and voice.TTS_ENGINE == "orpheus" and a.KEYS:
            try:
                audio = await asyncio.wait_for(b.orpheus(text, voice.ORPHEUS_VOICES[g]), timeout=18)
                tag = "orpheus-" + voice.ORPHEUS_VOICES[g]
            except Exception as e:
                print("[tts] orpheus failed:", repr(e)[:200], flush=True)
        if not audio and a.GEM_KEY:
            try:
                audio, m = await asyncio.wait_for(asyncio.to_thread(c.gemini, text), timeout=40)
                tag = "gemini-" + m
            except Exception as e:
                print("[tts] gemini tts failed:", repr(e)[:200], flush=True)
        if not audio:
            return JSONResponse({"error": "tts_unavailable"}, status_code=503)
        cache[key] = (audio, tag)
        while len(cache) > 60:
            cache.popitem(last=False)
    return Response(audio, media_type="audio/wav", headers={"Cache-Control": "no-store", "X-Voice": tag, "Access-Control-Expose-Headers": "X-Voice"})
def install(app):
    app.add_api_route("/api/tts", tts, methods=["POST"])
    app.router.routes.insert(0, app.router.routes.pop())
