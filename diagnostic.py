"""FA-only, read-only diagnostic. Independent implementation from Roland MIDI spec.
No arbitrary SysEx, DT1 writes, notes or persistence commands exposed."""
from contextlib import ExitStack
from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import time
import roland

IDENTITY_REQUEST=(0xF0,0x7E,0x7F,0x06,0x01,0xF7)
FAMILIES={0:"FA-06",1:"FA-08",2:"FA-07"}
ENGINES={89:"SN-A",95:"SN-S",87:"PCM-S",121:"GM2",88:"SN-D",86:"PCM-D",120:"GM2-D"}
def identity(packet):
    p=tuple(packet)
    if len(p)!=15 or p[:2]!=(0xF0,0x7E) or p[3:10]!=(6,2,0x41,0x77,2,0,0) or p[-1]!=0xF7:
        raise ValueError("Resposta de identidade não é FA-06/07/08.")
    roland.b7(p[1:-1])
    if p[2] not in range(16,32) or p[10] not in FAMILIES or p[11]!=0 or p[13]!=0:
        raise ValueError("Modelo/revisão inesperados.")
    return {"model":FAMILIES[p[10]],"device_id":p[2],"panel_device_id":p[2]+1,"revision_code":p[12],"identity_hex":bytes(p).hex(" ")}

def packed(n):
    if type(n)!=int or not 0<=n<2**28: raise ValueError("Endereço fora de 28 bits.")
    return tuple((n>>k)&127 for k in (21,14,7,0))
def number(a):
    if len(a)!=4: raise ValueError("Endereço precisa de 4 bytes.")
    return sum(v<<k for v,k in zip(roland.b7(a),(21,14,7,0)))

@dataclass(frozen=True)
class Block:
    name:str
    address:tuple
    size:int

def block(kind,part):
    roland.address(part)
    if kind=="part": return Block(kind,roland.address(part),0x4c)
    if kind=="zone": return Block(kind,(0x18,0,0x40+part-1,0),0x23)
    if kind=="eq": return Block(kind,(0x18,0,0x30+part-1,0),8)
    offsets={"sna":(2,0,0),"sna_mfx":(2,2,0)}
    if kind in offsets:
        a=packed(number((0x19,0,0,0))+(part-1)*(0x20<<14)+number((0,*offsets[kind])))
        return Block(kind,a,71 if kind=="sna" else 145)
    raise ValueError("Bloco não permitido.")

def request(kind,part,device):
    if type(device)!=int or not 16<=device<=31: raise ValueError("ID SysEx inválido")
    b=block(kind,part); payload=b.address+packed(b.size)
    return (0xf0,0x41,device,*roland.MODEL,0x11,*payload,roland.checksum(payload),0xf7)

def decode_fragment(packet,target,device):
    p=tuple(packet)
    if len(p)<14 or p[:7]!=(0xf0,0x41,device,*roland.MODEL,0x12) or p[-1]!=0xf7:
        raise ValueError("Resposta DT1 incorreta.")
    payload=roland.b7(p[7:-2])
    if roland.checksum(payload)!=p[-2]: raise ValueError("Checksum inválido.")
    start=number(payload[:4])-number(target.address); data=payload[4:]
    if start<0 or not data or start+len(data)>target.size: raise ValueError("Resposta fora do bloco.")
    return start,bytes(data)

def collect(fragments,target,device):
    data={}
    for p in fragments:
        start,part=decode_fragment(p,target,device)
        for i,v in enumerate(part,start):
            if i in data and data[i]!=v: raise ValueError("Fragmentos conflitantes.")
            data[i]=v
    if len(data)!=target.size: raise ValueError("Bloco incompleto.")
    return bytes(data[i] for i in range(target.size))

def decode_part(data,part):
    if len(data)!=0x4c: raise ValueError("Parte truncada.")
    roland.b7(data)
    if data[0]>15 or data[1]>1 or data[0x25]>1: raise ValueError("Campos Part inválidos.")
    return {"part":part,"engine":ENGINES.get(data[6],"desconhecido"),"channel":data[0]+1,"part_on":bool(data[1]),"bank_msb":data[6],"bank_lsb":data[7],"program_display":data[8]+1,"level":data[9],"pan":data[0x0a]-64,"cutoff":data[0x13]-64,"attack":data[0x15]-64,"release":data[0x17]-64,"mute":bool(data[0x25]),"chorus":data[0x2b],"reverb":data[0x2c]}
def decode_zone(data):
    if len(data)!=0x23 or data[2]>1 or data[0]>data[1]: raise ValueError("Zona inválida.")
    roland.b7(data)
    return {"key_low":data[0],"key_high":data[1],"keyboard_on":bool(data[2])}
def decode_eq(data):
    if len(data)!=8: raise ValueError("EQ truncado.")
    roland.b7(data)
    # Preserve exact raw bytes; do not pretend codes are frequencies.
    return {"raw_codes":list(data),"switch":bool(data[0])}
def decode_sna(data):
    if len(data)!=71: raise ValueError("SN-A truncado.")
    roland.b7(data)
    return {"name":data[:12].decode("ascii",errors="replace").strip(),"tone_level":data[0x10],"cutoff":data[0x13]-64,"attack":data[0x15]-64,"release":data[0x16]-64,"inst_variation_raw":data[0x20],"inst_number_raw":data[0x21],"modify_raw":list(data[0x22:0x42]),"mfx_on":bool(data[0x1f])}
def piano_fields(sna,confirmed_acoustic_piano=False):
    # Inst-number convention differs between panel and byte; caller must confirm piano category.
    if confirmed_acoustic_piano is not True: raise ValueError("Confirme no painel que o Inst é piano acústico.")
    a=sna["modify_raw"]
    if len(a)!=32 or not(0<=a[2]<=4 and 0<=a[3]<=63 and 0<=a[4]<=2 and 0<=a[5]<=10):
        raise ValueError("Modify não corresponde às faixas de piano.")
    return dict(string_resonance=a[0],key_off_resonance=a[1],hammer_noise=a[2]-2,stereo_width=a[3],nuance=a[4]+1,tone_character=a[5]-5)

def port_allowed(name):
    return bool(name) and not re.search(r"DAW|CTRL|^MIDI(?:IN|OUT)2",name,re.I)

class ReadSession:
    def __init__(self,inp,out,make_message,timeout=3):
        self.inp,self.out,self.make,self.timeout=inp,out,make_message,timeout
        self.device=None
    def _send(self,p):
        # Only internal calls construct read requests.
        list(self.inp.iter_pending())
        self.out.send(self.make("sysex",data=p[1:-1]))
    def _responses(self):
        deadline=time.monotonic()+self.timeout
        while time.monotonic()<deadline:
            for msg in self.inp.iter_pending():
                if msg.type=="sysex": yield tuple(msg.bytes())
            time.sleep(.01)
    def identify(self):
        self.device=None
        self._send(IDENTITY_REQUEST)
        for p in self._responses():
            try: info=identity(p)
            except ValueError: continue
            self.device=info["device_id"]
            return info
        raise TimeoutError("Nenhuma identidade válida FA. Verifique portas MIDI, Receive Exclusive e USB Driver.")
    def read(self,kind,part):
        if self.device is None: raise RuntimeError("Identifique FA primeiro.")
        target=block(kind,part); self._send(request(kind,part,self.device))
        data={}
        for p in self._responses():
            try: start,frag=decode_fragment(p,target,self.device)
            except ValueError: continue
            for i,v in enumerate(frag,start):
                if i in data and data[i]!=v: raise ValueError("Fragmentos conflitantes.")
                data[i]=v
            if len(data)==target.size:
                return bytes(data[i] for i in range(target.size))
        raise TimeoutError(f"Sem bloco completo {kind} para Part {part}.")

def snapshot_session(session,parts,include_deep=True):
    if not isinstance(parts,(tuple,list,range)) or not parts: raise ValueError("Selecione partes.")
    parts=list(parts)
    if len(set(parts))!=len(parts): raise ValueError("Partes repetidas.")
    for p in parts: roland.address(p)
    info=session.identify()
    result={"schema":2,"source":"physical_read_only","device":info,"created_utc":datetime.now(timezone.utc).isoformat(),"parts":[],"warnings":[]}
    for p in parts:
        raw=session.read("part",p)
        item=decode_part(raw,p); item["part_hex"]=raw.hex(" ")
        for kind,decode in (("zone",decode_zone),("eq",decode_eq)):
            try:
                raw=session.read(kind,p); item[kind]=decode(raw); item[kind+"_hex"]=raw.hex(" ")
            except (TimeoutError,ValueError) as e: result["warnings"].append(f"Part {p}: {e}")
        if include_deep and item["engine"]=="SN-A":
            for kind,decode in (("sna",decode_sna),("sna_mfx",lambda b:{"type_code":b[0],"chorus_send":b[2],"reverb_send":b[3]})):
                try:
                    raw=session.read(kind,p); item[kind]=decode(raw);item[kind+"_hex"]=raw.hex(" ")
                except (TimeoutError,ValueError) as e: result["warnings"].append(f"Part {p}: {e}")
        result["parts"].append(item)
    return result

def hardware_snapshot(input_name,output_name,parts,include_deep=True,timeout=2):
    if not port_allowed(input_name) or not port_allowed(output_name): raise ValueError("Selecione a porta musical FA, não DAW/CTRL.")
    import mido
    with ExitStack() as stack:
        inp=stack.enter_context(mido.open_input(input_name))
        out=stack.enter_context(mido.open_output(output_name))
        return snapshot_session(ReadSession(inp,out,mido.Message,timeout),parts,include_deep)

class FakeFA:
    """Synthetic fixture; no MIDI ports."""
    def identify(self):
        return identity(bytes.fromhex("F0 7E 10 06 02 41 77 02 00 00 00 00 01 00 F7"))
    def read(self,kind,part):
        b=bytearray(block(kind,part).size)
        if kind=="part":
            b[0]=part-1;b[1]=1;b[6:10]=bytes((89 if part==1 else 95,64,0,80));b[0x0a]=64
            b[0x13]=b[0x15]=b[0x17]=64;b[0x2c]=25
        elif kind=="zone":b[:3]=bytes((0,127,1 if part==1 else 0))
        elif kind=="sna":
            b[:12]=b"Mock Grand  ";b[0x10]=100;b[0x13]=b[0x15]=b[0x16]=64
            b[0x22:0x28]=bytes((64,64,2,63,0,5))
        return bytes(b)
def mock_snapshot(parts=range(1,17)):
    r=snapshot_session(FakeFA(),parts);r["source"]="synthetic_fixture";return r
def save_snapshot(r,path):
    # Never overwrite an existing diagnostic or backup.
    with Path(path).open("x",encoding="utf-8") as f: json.dump(r,f,ensure_ascii=False,indent=2)
