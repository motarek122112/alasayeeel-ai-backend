import os
from app_v16 import app
import tts_v10b, tts_v15a
skip = os.getenv("TTS_SKIP", "")
tts_v10b.CHAIN.append(("nutq", "NUTQ_API_KEY", tts_v15a.nutq))
rank = {"fish": 0, "nutq": 1, "speechify": 2, "eleven": 3, "nabrah": 4}
keep = [c for c in tts_v10b.CHAIN if c[0] not in skip]
tts_v10b.CHAIN[:] = sorted(keep, key=lambda c: rank.get(c[0], 9))
