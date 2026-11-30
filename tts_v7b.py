import asyncio, httpx
import voice
import tts_v7a as a
def orph_piece(piece, voice_name):
    last = None
    for k in a.KEYS:
        if a.blocked(a.kblock, k):
            continue
        try:
            r = httpx.post("https://api.groq.com/openai/v1/audio/speech", timeout=20, headers={"Authorization": "Bearer " + k}, json={"model": voice.ORPHEUS_MODEL, "voice": voice_name, "input": piece, "response_format": "wav"})
        except Exception as e:
            last = e
            continue
        if r.status_code == 200:
            return r.content
        if r.status_code in (429, 400, 401, 403):
            try:
                wait = float(r.headers.get("retry-after", "60"))
            except ValueError:
                wait = 60.0
            a.block(a.kblock, k, min(max(wait, 30.0), 3600.0))
        last = RuntimeError("orpheus %s %s" % (r.status_code, r.text[:120]))
    raise last or RuntimeError("orpheus: all keys blocked")
async def orpheus(text, voice_name):
    pieces = voice._chunks(text)
    if len(pieces) > voice.ORPHEUS_MAX_CHUNKS:
        raise RuntimeError("too long for orpheus quota")
    return a.wav_join(await asyncio.gather(*[asyncio.to_thread(orph_piece, p, voice_name) for p in pieces]))
