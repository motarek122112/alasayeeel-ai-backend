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
