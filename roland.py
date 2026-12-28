"""FA family read-only transport. No DT1 writer is exposed in this release."""
import time
MODEL=(0,0,0x77)
def b7(seq):
 if any(type(x)!=int or not 0<=x<=127 for x in seq): raise ValueError("Byte MIDI inválido")
 return tuple(seq)
def checksum(seq): return (-sum(b7(seq))) & 127
def address(part):
 if type(part)!=int or not 1<=part<=16: raise ValueError("Part 1..16")
 return (0x18,0,0x20+part-1,0)
def rq1(part,device=0x10):
 if not 0x10<=device<=0x1f: raise ValueError("ID SysEx de 16 a 31 (hex 10..1F; painel 17..32)")
 body=address(part)+(0,0,0,0x4c)
 return (0xf0,0x41,device,*MODEL,0x11,*body,checksum(body),0xf7)
def decode(packet,part,device=0x10):
 p=tuple(packet)
 if len(p)!=7+4+0x4c+2 or p[:7]!=(0xf0,0x41,device,*MODEL,0x12) or p[-1]!=0xf7: raise ValueError("Resposta não corresponde ao FA ou tamanho incorreto")
 if p[7:11]!=address(part) or checksum(p[7:-2])!=p[-2]: raise ValueError("Endereço/checksum incorreto")
 b=b7(p[11:-2])
 return {"part":part,"channel":b[0]+1,"bank_msb":b[6],"bank_lsb":b[7],"program_display":b[8]+1,"level":b[9],"cutoff":b[0x13]-64,"attack":b[0x15]-64,"release":b[0x17]-64,"chorus":b[0x2b],"reverb":b[0x2c]}
def ports():
 import mido
 return mido.get_input_names(),mido.get_output_names()
def read_part(input_name,output_name,part,device=0x10,timeout=3):
 import mido
 request=rq1(part,device)
 with mido.open_input(input_name) as inp, mido.open_output(output_name) as out:
  # Drain stale messages before sending one request.
  list(inp.iter_pending())
  out.send(mido.Message("sysex",data=request[1:-1]))
  deadline=time.monotonic()+timeout
  while time.monotonic()<deadline:
   for msg in inp.iter_pending():
    if msg.type=="sysex":
     try: return decode(msg.bytes(),part,device)
     except ValueError: pass
   time.sleep(.025)
 raise TimeoutError("Nenhuma resposta DT1 válida. Confira portas, Device ID, Receive Exclusive e driver.")
def mock(part):
 b=[0]*0x4c; b[0]=part-1; b[6:10]=[89,64,0,100]; b[0x13]=b[0x15]=b[0x17]=64; b[0x2c]=25
 body=address(part)+tuple(b)
 return decode((0xf0,0x41,0x10,*MODEL,0x12,*body,checksum(body),0xf7),part)
