import os
from app_v9 import app
import tts_v10b, tts_v11, tts_v12a
skip = os.getenv("TTS_SKIP", "")
tts_v10b.CHAIN.append(("nabrah", "NABRAH_API_KEY", tts_v12a.nabrah))
rank = {"speechify": 0, "eleven": 1, "nabrah": 2}
keep = [c for c in tts_v10b.CHAIN if c[0] not in skip]
tts_v10b.CHAIN[:] = sorted(keep, key=lambda c: rank.get(c[0], 9))
tts_v11.install(app)
