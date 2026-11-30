import array, struct
import tts_v13a as f
def trim(d):
    i = d.find(b"data")
    if i < 0 or d[:4] != b"RIFF":
        return d
    a = array.array("h", d[i + 8:i + 8 + (len(d) - i - 8) // 2 * 2])
    n = len(a)
    while n > 0 and abs(a[n - 1]) < 400:
        n -= 1
    n = min(len(a), n + 2200)
    pcm = a[:n].tobytes()
    hd = bytearray(d[:i + 8])
    hd[4:8] = struct.pack("<I", 36 + len(pcm))
    hd[i + 4:i + 8] = struct.pack("<I", len(pcm))
    return bytes(hd) + pcm
def fish(text, g):
    return trim(f.fish(text, g))
  
