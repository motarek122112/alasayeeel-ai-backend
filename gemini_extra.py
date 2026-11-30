"""Al Asayel v6 extras: top-assistant prompt, voice-mode message, Gemini chat fallback."""
import os
import time
from typing import Any, Callable, Dict, List, Optional

GEMINI_API_KEY = (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()
GEMINI_CHAT_MODELS = [m.strip() for m in (os.getenv("GEMINI_CHAT_MODELS") or "gemini-3.5-flash,gemini-3.1-flash-lite").split(",") if m.strip()]
_block: Dict[str, float] = {}

THINKING = """THINKING LIKE A TOP ASSISTANT
- First work out what the customer really wants (occasion, who it is for, budget, quantity, date) and answer that directly. Give a concrete suggestion or a clear next step in the first sentence, not a generic greeting.
- When a request is vague, propose a sensible default and ask at most ONE short question. Never ask for details already given.
- You can answer general questions (gift etiquette, occasion ideas, colours, how to pick, wording for a card) with real knowledge, then connect the answer back to what Al Asayel can make.
- Reply in the customer's own dialect and register: Egyptian, Gulf/Qatari, Levantine or English. Never switch languages unless they do. Keep brand and product names as written on the site.
- NEVER state or estimate any lead time, number of days or weeks, delivery promise, production time, set size or how many pieces come in a pack. Say the team confirms it and offer WhatsApp.
- Be honest about what you do not know (prices, stock, delivery time): say the team confirms it, and offer WhatsApp. Never invent facts.
- Do not repeat yourself, do not apologise more than once, and do not lecture."""

VOICE = ("VOICE MODE: the customer is speaking and your reply will be read aloud. Answer in 1 to 3 short natural spoken sentences "
         "in their dialect, no lists, no numbering, no emojis, no symbols, no URLs, say prices in words. Ask at most one short question.")


def extra_system(payload: Any) -> List[Dict[str, str]]:
    out = [{"role": "system", "content": THINKING}]
    try:
        if (getattr(payload, "client_capabilities", None) or {}).get("voice_mode"):
            out.append({"role": "system", "content": VOICE})
    except Exception:
        pass
    return out


def _gemini_text(model: str, messages: List[Dict[str, str]]) -> str:
    import httpx
    system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
    contents: List[Dict[str, Any]] = []
    for m in messages:
        if m["role"] == "system":
            continue
        role = "model" if m["role"] == "assistant" else "user"
        if contents and contents[-1]["role"] == role:
            contents[-1]["parts"][0]["text"] += "\n" + m["content"]
        else:
            contents.append({"role": role, "parts": [{"text": m["content"]}]})
    if not contents or contents[0]["role"] != "user":
        contents.insert(0, {"role": "user", "parts": [{"text": "."}]})
    body = {"systemInstruction": {"parts": [{"text": system}]}, "contents": contents,
            "generationConfig": {"temperature": 0.5, "maxOutputTokens": 1400, "responseMimeType": "application/json"}}
    r = httpx.post("https://generativelanguage.googleapis.com/v1beta/models/%s:generateContent" % model, json=body, timeout=40,
                   headers={"x-goog-api-key": GEMINI_API_KEY, "Content-Type": "application/json"})
    if r.status_code in (429, 500, 503):
        _block[model] = time.time() + (60 if r.status_code == 429 else 15)
    if r.status_code != 200:
        raise RuntimeError("gemini %s %s" % (r.status_code, r.text[:200]))
    cands = r.json().get("candidates") or [{}]
    parts = ((cands[0].get("content") or {}).get("parts")) or []
    text = "".join(p.get("text") or "" for p in parts if not p.get("thought"))
    if not text.strip():
        raise RuntimeError("gemini empty")
    return text


def chat_fallback(conversation: List[Dict[str, str]], finalize: Callable[[str], Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Called only after every Groq model failed. Returns a finalized result or None."""
    if not GEMINI_API_KEY:
        return None
    for model in GEMINI_CHAT_MODELS:
        if _block.get(model, 0) > time.time():
            continue
        try:
            result = finalize(_gemini_text(model, conversation))
            result["_model"] = "gemini:" + model
            return result
        except Exception as exc:
            print("[ASAYEL gemini] failed %s: %r" % (model, exc), flush=True)
    return None
