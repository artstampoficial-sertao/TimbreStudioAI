"""Descriptors of local, user-supplied PCM WAV, not instrument recognition."""
import math
import struct
import wave

def db(value):
    return round(20 * math.log10(max(value, 1e-12)), 2)

def analyze(path, start=0):
    if not isinstance(start, (int, float)) or not math.isfinite(start) or start < 0:
        raise ValueError("Informe um início em segundos maior ou igual a zero.")
    with wave.open(str(path), "rb") as w:
        sr, ch, width = w.getframerate(), w.getnchannels(), w.getsampwidth()
        if width != 2 or ch not in (1, 2):
            raise ValueError("Use WAV PCM 16 bits, mono ou estéreo.")
        if not 8000 <= sr <= 192000 or not w.getnframes():
            raise ValueError("WAV vazio ou taxa de amostragem não suportada.")
        total = w.getnframes()
        pos = int(start * sr)
        if pos >= total:
            raise ValueError("O trecho começa depois do fim do arquivo. Reduza o início.")
        w.setpos(pos)
        frames = w.readframes(min(total - pos, sr * 12))
    if not frames or len(frames) % (2 * ch):
        raise ValueError("WAV incompleto ou sem amostras válidas.")
    raw = struct.unpack("<" + "h" * (len(frames)//2), frames)
    x = [sum(raw[i:i+ch]) / (32768 * ch) for i in range(0, len(raw), ch)]
    digital_peak = max(map(abs, raw)) / 32768
    peak = max(map(abs, x))
    rms = math.sqrt(sum(v*v for v in x) / len(x))
    if digital_peak < .001:
        raise ValueError("Áudio praticamente silencioso. Aumente o nível na origem e grave novamente.")
    if peak < .001:
        raise ValueError("O sinal ficou praticamente nulo ao combinar os canais. Verifique a fase estéreo ou grave em mono.")
    step = max(1, sr//100)
    env = [math.sqrt(sum(t*t for t in x[i:i+step])/len(x[i:i+step]))
           for i in range(0, len(x), step)]
    im = max(range(len(env)), key=env.__getitem__)
    onset = next(i for i, v in enumerate(env) if v >= env[im]*.1)
    diff = math.sqrt(sum((b-a)**2 for a, b in zip(x, x[1:]))/max(1, len(x)-1))/max(rms, 1e-9)
    return {"sample_rate":sr, "channels":ch, "start_seconds":round(pos/sr,3),
            "file_seconds":round(total/sr,3), "analyzed_seconds":round(len(x)/sr,3),
            "rms_dbfs":db(rms), "peak_dbfs":db(peak), "channel_peak_dbfs":db(digital_peak),
            "near_clip_percent":round(100 * sum(abs(v)>=32700 for v in raw)/len(raw), 3),
            "leading_quiet_ms":round(onset * step * 1000/sr,1),
            "attack_to_peak_ms":round((im-onset)*step*1000/sr,1),
            "brightness_proxy":round(diff*sr/44100,4),
            "truncated":total-pos>sr*12}

def compare(reference, candidate):
    if reference["sample_rate"] != candidate["sample_rate"]:
        raise ValueError("Compare WAVs com a mesma taxa de amostragem.")
    return {k:round(candidate[k]-reference[k],4) for k in
            ("rms_dbfs","peak_dbfs","attack_to_peak_ms","brightness_proxy")}
