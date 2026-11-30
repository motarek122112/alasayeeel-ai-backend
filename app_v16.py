import os
from app_v9 import app
import tts_v10b, tts_v14, tts_v12a, tts_v13a
skip = os.getenv("TTS_SKIP", "")
tts_v10b.CHAIN.append(("fish", "FISH_API_KEY", tts_v13a.fish))
tts_v10b.CHAIN.append(("nabrah", "NABRAH_API_KEY", tts_v12a.nabrah))
rank = {"fish": 0, "speechify": 1, "eleven": 2, "nabrah": 3}
keep = [c for c in tts_v10b.CHAIN if c[0] not in skip]
tts_v10b.CHAIN[:] = sorted(keep, key=lambda c: rank.get(c[0], 9))
tts_v14.install(app)
