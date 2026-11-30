import os
from app_v9 import app
import tts_v10b, tts_v11
skip = os.getenv("TTS_SKIP", "")
keep = [c for c in tts_v10b.CHAIN if c[0] not in skip]
keep.sort(key=lambda c: c[0] != "speechify")
tts_v10b.CHAIN[:] = keep
tts_v11.install(app)
