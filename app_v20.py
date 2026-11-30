from app_v19 import app
import tts_v10b, tts_v17a
tts_v10b.CHAIN[:] = [(n, e, tts_v17a.fish if n == "fish" else fn) for n, e, fn in tts_v10b.CHAIN]
