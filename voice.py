"""Voice for the Al Asayel chatbot: speech-to-text (Groq Whisper) and Qatari text-to-speech (Microsoft ar-QA neural voices)."""
import asyncio, hashlib, io, os, re
from collections import OrderedDict
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel

router = APIRouter()
GROQ_KEY = next((os.getenv(k, "").strip() for k in ("GROQ_API_KEY", "GROQ_KEY", "GROQ_API_TOKEN", "GROQ_TOKEN") if os.getenv(k, "").strip()), "")
STT_MODEL = os.getenv("STT_MODEL", "whisper-large-v3")
VOICES = {"female": "ar-QA-AmalNeural", "male": "ar-QA-MoazNeural"}
EN_VOICES = {"female": "en-GB-SoniaNeural", "male": "en-GB-RyanNeural"}
MAX_AUDIO = 8 * 1024 * 1024
_cache: "OrderedDict[str, bytes]" = OrderedDict()
_dialect_cache: "OrderedDict[str, str]" = OrderedDict()

STT_PROMPT = "محادثة باللهجة القطرية والخليجية مع متجر الأصايل: بوكسات هدايا، أكواب مطبوعة بالاسم، توزيعات، أكريليك، طلب، سعر، توصيل."
DIALECT_SYS = (
    "حوّل النص التالي إلى لهجة قطرية خليجية طبيعية مناسبة للنطق بصوت عالٍ، بنفس المعنى تماماً. "
    "اجعله قصيراً ودافئاً ومهذباً (جملتان إلى أربع). لا تغيّر الأسماء ولا الأرقام ولا الأسعار. "
    "لا تستخدم رموزاً أو إيموجي أو روابط أو علامات تنسيق. أعد النص فقط."
)

def clean_for_speech(t: str) -> str:
    t = re.sub(r"https?://\S+", " ", t or "")
    t = re.sub(r"[`*_#>~|]+", " ", t)
    t = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F]", " ", t)
    t = re.sub(r"^\s*[-•]\s+", "", t, flags=re.M)
    t = re.sub(r"\s+", " ", t).strip()
    return t[:700]

def _dialectize(text: str) -> str:
    if not GROQ_KEY or not re.search(r"[\u0600-\u06FF]", text):
        return text
    k = hashlib.sha1(text.encode()).hexdigest()
    if k in _dialect_cache:
        return _dialect_cache[k]
    try:
        from groq import Groq
        r = Groq(api_key=GROQ_KEY, timeout=8).chat.completions.create(
            model="openai/gpt-oss-20b", temperature=0.4, max_tokens=500, reasoning_effort="low",
            messages=[{"role": "system", "content": DIALECT_SYS}, {"role": "user", "content": text}])
        out = clean_for_speech((r.choices[0].message.content or "").strip())
        if 3 < len(out) < 900:
            _dialect_cache[k] = out
            while len(_dialect_cache) > 200:
                _dialect_cache.popitem(last=False)
            return out
    except Exception as e:
        print("[voice] dialect fallback:", repr(e)[:200], flush=True)
    return text

class TTSPayload(BaseModel):
    text: str
    gender: str = "female"
    dialect: bool = True

async def _synth(text: str, voice: str) -> bytes:
    import edge_tts
    buf = bytearray()
    async for ch in edge_tts.Communicate(text, voice, rate="-4%").stream():
        if ch["type"] == "audio":
            buf += ch["data"]
    return bytes(buf)

@router.post("/api/tts")
async def tts(p: TTSPayload):
    text = clean_for_speech(p.text)
    if not text:
        return JSONResponse({"error": "empty"}, status_code=400)
    ar = bool(re.search(r"[\u0600-\u06FF]", text))
    g = "male" if p.gender == "male" else "female"
    voice = (VOICES if ar else EN_VOICES)[g]
    if ar and p.dialect:
        text = await asyncio.to_thread(_dialectize, text)
    key = voice + "|" + hashlib.sha1(text.encode()).hexdigest()
    if key in _cache:
        audio = _cache[key]
    else:
        try:
            audio = await asyncio.wait_for(_synth(text, voice), timeout=25)
        except Exception as e:
            print("[voice] tts error:", repr(e)[:300], flush=True)
            return JSONResponse({"error": "tts_unavailable"}, status_code=503)
        if not audio:
            return JSONResponse({"error": "tts_empty"}, status_code=503)
        _cache[key] = audio
        while len(_cache) > 60:
            _cache.popitem(last=False)
    return Response(audio, media_type="audio/mpeg", headers={"Cache-Control": "no-store", "X-Spoken-Text": "1", "Access-Control-Expose-Headers": "X-Voice"} | {"X-Voice": voice})

@router.post("/api/stt")
async def stt(request: Request):
    if not GROQ_KEY:
        return JSONResponse({"error": "stt_not_configured"}, status_code=503)
    data = await request.body()
    if len(data) < 800:
        return JSONResponse({"error": "too_short", "text": ""}, status_code=400)
    if len(data) > MAX_AUDIO:
        return JSONResponse({"error": "too_large"}, status_code=413)
    ct = (request.headers.get("content-type") or "").lower()
    ext = "webm"
    for k, v in (("mp4", "mp4"), ("m4a", "m4a"), ("aac", "m4a"), ("ogg", "ogg"), ("wav", "wav"), ("mpeg", "mp3"), ("mp3", "mp3"), ("webm", "webm")):
        if k in ct:
            ext = v
            break
    lang = (request.query_params.get("lang") or "ar")[:2]
    def run():
        from groq import Groq
        r = Groq(api_key=GROQ_KEY, timeout=30).audio.transcriptions.create(
            file=("speech." + ext, data), model=STT_MODEL, language=lang, temperature=0,
            prompt=STT_PROMPT if lang == "ar" else None, response_format="json")
        return (getattr(r, "text", "") or "").strip()
    try:
        text = await asyncio.wait_for(asyncio.to_thread(run), timeout=40)
    except Exception as e:
        print("[voice] stt error:", repr(e)[:300], flush=True)
        return JSONResponse({"error": "stt_failed"}, status_code=503)
    return {"text": text}
