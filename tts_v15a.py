import os, re
import tts_v10a as p
VOICES = {"female": "noura", "male": "hamdan"}
def nutq(text, g):
    hdr = {"Authorization": "Bearer " + os.getenv("NUTQ_API_KEY", "")}
    body = {"text": text, "voice": os.getenv("NUTQ_VOICE_" + g[0].upper(), VOICES[g]), "model": "nutq-speak-2-flash"}
    try:
        return p.call("https://nutq.dev/v1/speech", hdr, body).content
    except RuntimeError as e:
        if re.search(" 4[0-9][0-9] ", str(e)):
            raise p.Quota(str(e))
        raise
