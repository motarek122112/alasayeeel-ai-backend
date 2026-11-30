import os
from app_v18 import app
import tts_v10b, tts_v16a
skip = os.getenv("TTS_SKIP", "")
tts_v10b.CHAIN.append(("camb", "CAMB_API_KEY", tts_v16a.camb))
rank = {"fish": 0, "nutq": 1, "camb": 2, "speechify": 3, "eleven": 4, "nabrah": 5}
keep = [c for c in tts_v10b.CHAIN if c[0] not in skip]
tts_v10b.CHAIN[:] = sorted(keep, key=lambda c: rank.get(c[0], 9))
