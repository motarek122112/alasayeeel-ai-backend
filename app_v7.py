"""Al Asayel v6 launcher: wraps main.py without editing it. Start with: uvicorn app_v6:app"""
import main
import gemini_extra

_orig_conversation = main._conversation
_orig_chat_sync = main._chat_sync


def _conversation_v6(payload):
    conv = _orig_conversation(payload)
    extra = gemini_extra.extra_system(payload)
    i = 0
    while i < len(conv) and conv[i].get("role") == "system":
        i += 1
    return conv[:i] + extra + conv[i:]


def _chat_sync_v6(payload):
    try:
        return _orig_chat_sync(payload)
    except Exception as exc:
        conv = main._conversation(payload)
        res = gemini_extra.chat_fallback(
            conv, lambda t: main._finalize_result(main._sanitize_result(main._extract_json(t)), payload))
        if res is not None:
            return res
        raise exc


main._conversation = _conversation_v6
main._chat_sync = _chat_sync_v6
app = main.app

# ---- v7: long-audio STT timeout + human-only TTS (no Edge fallback) ----
import voice
import tts_v7


def _gemini_stt_v7(data, ext, model):
    import base64, time, httpx
    body = {"contents": [{"parts": [{"text": voice.GEM_STT_PROMPT}, {"inlineData": {"mimeType": voice._gem_mime(ext), "data": base64.b64encode(data).decode()}}]}],
            "generationConfig": {"temperature": 0}}
    r = httpx.post("https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % model, json=body, timeout=42,
                   headers={"x-goog-api-key": voice.GEMINI_KEY, "Content-Type": "application/json"})
    if r.status_code in (429, 500, 503):
        voice._gem_block[model] = time.time() + (60 if r.status_code == 429 else 20)
    if r.status_code != 200:
        raise RuntimeError("gemini %s %s" % (r.status_code, r.text[:160]))
    parts = (((r.json().get("candidates") or [{}])[0].get("content") or {}).get("parts")) or []
    return " ".join((p.get("text") or "") for p in parts).strip()


voice._gemini_stt = _gemini_stt_v7
tts_v7.install(main.app)
