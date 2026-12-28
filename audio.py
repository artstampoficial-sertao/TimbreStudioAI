"""Local descriptors of user-provided, isolated PCM WAV. Never downloads or generates music."""
import math, struct, wave
def analyze(path):
 with wave.open(str(path),"rb") as w:
  sr=w.getframerate(); ch=w.getnchannels(); width=w.getsampwidth()
  if width!=2 or ch not in (1,2): raise ValueError("Use WAV PCM 16 bits, mono ou estéreo.")
  if not 8000<=sr<=192000 or w.getnframes()==0: raise ValueError("WAV inválido.")
  frames=w.readframes(min(w.getnframes(),sr*12))
 raw=struct.unpack("<"+"h"*(len(frames)//2),frames)
 x=[sum(raw[i:i+ch])/(32768*ch) for i in range(0,len(raw),ch)]
 peak=max(map(abs,x)); rms=math.sqrt(sum(v*v for v in x)/len(x))
 if peak<.001: raise ValueError("Áudio praticamente silencioso.")
 step=max(1,sr//100)
 env=[math.sqrt(sum(t*t for t in x[i:i+step])/len(x[i:i+step])) for i in range(0,len(x),step)]
 im=max(range(len(env)),key=env.__getitem__)
 onset=next(i for i,v in enumerate(env) if v>=env[im]*.1)
 # Ratio of high-frequency energy proxy (first difference), not spectrum centroid.
 diff=math.sqrt(sum((b-a)**2 for a,b in zip(x,x[1:]))/max(1,len(x)-1))/max(rms,1e-9)
 return {"sample_rate":sr,"channels":ch,"analyzed_seconds":round(len(x)/sr,3),"rms_dbfs":round(20*math.log10(max(rms,1e-12)),2),"peak_dbfs":round(20*math.log10(peak),2),"attack_to_peak_ms":round((im-onset)*step*1000/sr,1),"brightness_proxy":round(diff*sr/44100,4)}
def compare(reference,candidate):
 if reference["sample_rate"]!=candidate["sample_rate"]: raise ValueError("Compare WAVs com a mesma taxa de amostragem.")
 return {k:round(candidate[k]-reference[k],4) for k in ("rms_dbfs","peak_dbfs","attack_to_peak_ms","brightness_proxy")}
