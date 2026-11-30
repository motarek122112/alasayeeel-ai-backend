import os, re
import tts_v10a as p
REF = {"female": "0d5a7ad85f8e4dc19935b734ddbdd22a", "male": "10c5c2a37a284a81bb0cf3c53955d795"}
def fish(text, g):
    hdr = {"Authorization": "Bearer " + os.getenv("FISH_API_KEY", ""), "model": "s2.1-pro-free"}
    body = {"text": text, "reference_id": os.getenv("FISH_VOICE_" + g[0].upper(), REF[g]), "format": "wav", "latency": "low", "normalize": True}
    try:
        return p.call("https://api.fish.audio/v1/tts", hdr, body).content
    except RuntimeError as e:
        if re.search(" 4[0-9][0-9] ", str(e)):
            raise p.Quota(str(e))
        raise
