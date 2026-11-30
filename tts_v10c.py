import time
import tts_v7a as a, tts_v7b as b, tts_v7c as c
def retry(fn, hard):
    def wrap(*x):
        err = None
        for i in range(3):
            try:
                r = fn(*x)
                a.gblock.pop(x[0], None) if fn is c_orig else None
                return r
            except Exception as e:
                err = e
                if any(h in str(e) for h in hard):
                    raise
                time.sleep(0.8)
        raise err
    return wrap
c_orig = c.gem_piece
c.gem_piece = retry(c.gem_piece, (" 429", " 400", " 403", "empty"))
b.orph_piece = retry(b.orph_piece, (" 429", " 400", " 401", " 403", "blocked"))
