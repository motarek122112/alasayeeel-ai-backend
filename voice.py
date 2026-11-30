"""Voice for the Al Asayel chatbot: speech-to-text (Groq Whisper) and Qatari text-to-speech (Microsoft ar-QA neural voices)."""
import asyncio, hashlib, io, os, re, time, wave
from collections import OrderedDict
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel

router = APIRouter()
GROQ_KEY = next((os.getenv(k, "").strip() for k in ("GROQ_API_KEY", "GROQ_KEY", "GROQ_API_TOKEN", "GROQ_TOKEN") if os.getenv(k, "").strip()), "")
STT_MODEL = os.getenv("STT_MODEL", "whisper-large-v3")
GEMINI_KEY = next((os.getenv(k, "").strip() for k in ("GEMINI_API_KEY", "GOOGLE_API_KEY") if os.getenv(k, "").strip()), "")
GEMINI_STT_MODELS = [m.strip() for m in os.getenv("GEMINI_STT_MODELS", "gemini-3.5-transcribe,gemini-3.1-flash-lite").split(",") if m.strip()]
_gem_block = {}  # model -> time.time() until which it is skipped after a 429/503
VOICES = {"female": "ar-QA-AmalNeural", "male": "ar-QA-MoazNeural"}
EN_VOICES = {"female": "en-GB-SoniaNeural", "male": "en-GB-RyanNeural"}
TTS_KEY = os.getenv("GROQ_TTS_KEY", "").strip() or GROQ_KEY  # optional separate Groq key (org that accepted the Orpheus terms)
ORPHEUS_MODEL = os.getenv("ORPHEUS_MODEL", "canopylabs/orpheus-arabic-saudi")
ORPHEUS_VOICES = {"female": os.getenv("ORPHEUS_VOICE_F", "lulwa"), "male": os.getenv("ORPHEUS_VOICE_M", "fahad")}
TTS_ENGINE = os.getenv("TTS_ENGINE", "orpheus").lower()  # orpheus (Groq, human-like) | edge
ORPHEUS_MAX_CHUNKS = int(os.getenv("ORPHEUS_MAX_CHUNKS", "2"))  # longer replies go straight to Edge to save the free quota
_orph_block_until = 0.0  # after a 429 (rate/daily limit) skip Orpheus for a while so replies stay fast
MAX_AUDIO = 8 * 1024 * 1024
_cache: "OrderedDict[str, bytes]" = OrderedDict()
_dialect_cache: "OrderedDict[str, str]" = OrderedDict()

HALLUCINATIONS = {"thank you", "thanks", "thanks for watching", "thank you for watching", "bye", "you", "i need some coffee", "hello im with you", "hello this is mike", "شكرا", "شكرا لك", "شكرا للمشاهدة", "شكرا لمشاهدتكم", "شكرا على المشاهدة", "اشترك في القناة", "لا تنسى الاشتراك", "ترجمة نانسي قنقر", "ترجمة", "اشتركوا في القناة", "الى اللقاء", "الى اللقاء في الحلقة القادمة", "صمت", "موسيقى"}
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

def _chunks(text: str, limit: int = 180):
    parts = [p.strip() for p in re.split(r"(?<=[.!?؟،,;؛])\s+", text) if p.strip()]
    out, cur = [], ""
    for p in parts:
        if cur and len(cur) + len(p) + 1 > limit:
            out.append(cur); cur = p
        else:
            cur = (cur + " " + p).strip()
    if cur:
        out.append(cur)
    final = []
    for c in out:
        while len(c) > limit + 40:
            cut = c.rfind(" ", 0, limit) or limit
            final.append(c[:cut]); c = c[cut:].strip()
        final.append(c)
    return final[:6]

def _orpheus_one(piece: str, voice: str) -> bytes:
    import httpx
    r = httpx.post("https://api.groq.com/openai/v1/audio/speech", timeout=20,
                   headers={"Authorization": "Bearer " + TTS_KEY},
                   json={"model": ORPHEUS_MODEL, "voice": voice, "input": piece, "response_format": "wav"})
    if r.status_code == 429:
        global _orph_block_until
        try:
            wait = float(r.headers.get("retry-after", "60"))
        except ValueError:
            wait = 60.0
        _orph_block_until = time.time() + min(max(wait, 30.0), 3600.0)
    if r.status_code != 200:
        raise RuntimeError("orpheus %s %s" % (r.status_code, r.text[:200]))
    return r.content

async def _orpheus(text: str, voice: str) -> bytes:
    pieces = _chunks(text)
    if len(pieces) > ORPHEUS_MAX_CHUNKS:
        raise RuntimeError("too long for orpheus quota, using edge")
    wavs = await asyncio.gather(*[asyncio.to_thread(_orpheus_one, p, voice) for p in pieces])
    if len(wavs) == 1:
        return wavs[0]
    out = io.BytesIO(); w = None
    for b in wavs:
        with wave.open(io.BytesIO(b)) as r:
            if w is None:
                w = wave.open(out, "wb"); w.setparams(r.getparams())
            w.writeframes(r.readframes(r.getnframes()))
    w.close()
    return out.getvalue()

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
    use_orpheus = ar and TTS_ENGINE == "orpheus" and bool(TTS_KEY) and time.time() >= _orph_block_until
    mime = "audio/mpeg"
    if ar and p.dialect:
        text = await asyncio.to_thread(_dialectize, text)
    key = ("o" if use_orpheus else "e") + voice + "|" + hashlib.sha1(text.encode()).hexdigest()
    if key in _cache:
        audio, mime = _cache[key]
    else:
        audio = b""
        if use_orpheus:
            try:
                audio = await asyncio.wait_for(_orpheus(text, ORPHEUS_VOICES[g]), timeout=20)
            except Exception as e:
                print("[voice] orpheus failed, edge fallback:", repr(e)[:300], flush=True)
                use_orpheus = False
        if not audio:
            try:
                audio = await asyncio.wait_for(_synth(text, voice), timeout=25)
            except Exception as e:
                print("[voice] tts error:", repr(e)[:300], flush=True)
                return JSONResponse({"error": "tts_unavailable"}, status_code=503)
        if not audio:
            return JSONResponse({"error": "tts_empty"}, status_code=503)
        mime = "audio/wav" if use_orpheus else "audio/mpeg"
        _cache[key] = (audio, mime)
        while len(_cache) > 60:
            _cache.popitem(last=False)
    return Response(audio, media_type=mime, headers={"Cache-Control": "no-store", "X-Spoken-Text": "1", "Access-Control-Expose-Headers": "X-Voice"} | {"X-Voice": ("orpheus-" + ORPHEUS_VOICES[g]) if use_orpheus else voice})

GEM_STT_PROMPT = ("اكتب نص هذا التسجيل الصوتي حرفياً كما قيل، بنفس لهجة المتحدث (مصرية أو خليجية أو قطرية أو شامية) وبالحروف العربية. "
                  "الكلمات الإنجليزية المنطوقة اكتبها بالإنجليزية. المحادثة مع متجر هدايا وطباعة في قطر (بوكسات هدايا، أكواب بالاسم، توزيعات، أكريليك). "
                  "لا تترجم ولا تضف شرحاً ولا تعليقاً. إذا لم يوجد كلام واضح أعد نصاً فارغاً.")
_FILLERS = re.compile(r"(?:(?<=\s)|^)(?:ا{2,}|ام+|اه+|ايه+|ممم+|هه+|اممم+)(?=\s|$)")

def _gem_mime(ext: str) -> str:
    return {"mp4": "audio/mp4", "m4a": "audio/mp4", "webm": "audio/webm", "ogg": "audio/ogg", "wav": "audio/wav", "mp3": "audio/mp3"}.get(ext, "audio/mp4")

def _gemini_stt(data: bytes, ext: str, model: str) -> str:
    import base64, httpx
    body = {"contents": [{"parts": [{"text": GEM_STT_PROMPT}, {"inlineData": {"mimeType": _gem_mime(ext), "data": base64.b64encode(data).decode()}}]}],
            "generationConfig": {"temperature": 0}}
    r = httpx.post("https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % model, json=body, timeout=25,
                   headers={"x-goog-api-key": GEMINI_KEY, "Content-Type": "application/json"})
    if r.status_code in (429, 500, 503):
        _gem_block[model] = time.time() + (60 if r.status_code == 429 else 20)
    if r.status_code != 200:
        raise RuntimeError("gemini %s %s" % (r.status_code, r.text[:160]))
    parts = (((r.json().get("candidates") or [{}])[0].get("content") or {}).get("parts")) or []
    return " ".join((p.get("text") or "") for p in parts).strip()

def _whisper(data: bytes, ext: str, lang: str) -> str:
    from groq import Groq
    # no prompt: on Egyptian/Gulf speech the prompt made Whisper truncate or loop
    r = Groq(api_key=GROQ_KEY, timeout=30).audio.transcriptions.create(
        file=("speech." + ext, data), model=STT_MODEL, language=lang, temperature=0, response_format="verbose_json")
    segs = getattr(r, "segments", None) or (r.get("segments") if isinstance(r, dict) else None) or []
    keep = []
    for sg in segs:
        g = (lambda k, d=None: sg.get(k, d) if isinstance(sg, dict) else getattr(sg, k, d))
        t = (g("text", "") or "").strip()
        if not t:
            continue
        nsp, alp = g("no_speech_prob", 0) or 0, g("avg_logprob", 0) or 0
        if (nsp > 0.6 and alp < -0.5) or alp < -1.4:
            continue
        keep.append(t)
    return " ".join(keep).strip() if segs else (getattr(r, "text", "") or "").strip()

def _stt_chain(data: bytes, ext: str, lang: str):
    """Gemini transcription first (best on Egyptian/Gulf speech), Whisper as the safety net."""
    if GEMINI_KEY and lang == "ar":
        for m in GEMINI_STT_MODELS:
            if _gem_block.get(m, 0) > time.time():
                continue
            try:
                return _gemini_stt(data, ext, m), "gemini:" + m
            except Exception as e:
                print("[voice] gemini stt failed", m, repr(e)[:200], flush=True)
    if GROQ_KEY:
        return _whisper(data, ext, lang), "whisper"
    raise RuntimeError("no stt engine")

@router.post("/api/stt")
async def stt(request: Request):
    if not (GROQ_KEY or GEMINI_KEY):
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
    if lang not in ("ar", "en"):
        lang = "ar"
    try:
        text, engine = await asyncio.wait_for(asyncio.to_thread(_stt_chain, data, ext, lang), timeout=45)
    except Exception as e:
        print("[voice] stt error:", repr(e)[:300], flush=True)
        return JSONResponse({"error": "stt_failed"}, status_code=503)
    text = _FILLERS.sub(" ", text or "")
    text = re.sub(r"\s+", " ", text).strip()
    norm = re.sub(r"[^\w\u0600-\u06FF ]+", "", text).strip().lower()
    if norm in HALLUCINATIONS or len(norm) < 2:
        text = ""
    if lang == "ar" and text and not re.search(r"[\u0600-\u06FF]", text) and len(norm) < 40:
        text = ""
    return {"text": text, "engine": engine}
