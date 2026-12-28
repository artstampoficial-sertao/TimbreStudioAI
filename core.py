import json, re, unicodedata, copy
from pathlib import Path
CAT=json.loads(Path(__file__).with_name("catalog.json").read_text(encoding="utf-8"))
BASES=CAT["bases"]
RECIPES=CAT["recipes"]
LIMITS={"level":(0,127),"cutoff":(-64,63),"attack":(-64,63),"release":(-64,63),"reverb":(0,127),"chorus":(0,127)}
OFFSETS={"level":0x09,"cutoff":0x13,"attack":0x15,"release":0x17,"reverb":0x2c,"chorus":0x2b}
def normalize(s):
 return ''.join(c for c in unicodedata.normalize("NFKD",s.lower()) if not unicodedata.combining(c))
def tokens(s): return set(re.findall(r'[a-z0-9]+',normalize(s)))
def recommend(prompt):
 q=tokens(prompt)
 def score(r):
  a=tokens(r["reference"]); b=tokens(" ".join([r["name"],r["brand"],r["category"]," ".join(r["tags"])]))
  return 4*len(q&a)+2*len(q&b)+(5 if r["category"]=="Worship" and q&{"pad","worship","adoracao"} else 0)
 return sorted(RECIPES,key=score,reverse=True)
def adapt(recipe,prompt):
 p=copy.deepcopy(recipe); t=tokens(prompt)
 for l in p["layers"][:1]:
  if t&{"abafado","escuro","suave","aveludado","quente"}: l["cutoff"]-=5
  if t&{"brilhante","cristal","brilho","definido"}: l["cutoff"]+=5
  if t&{"ambiente","ambiencia","atmosferico"}: l["reverb"]+=10
  if t&{"seco","seca"}: l["reverb"]-=10
  for k,(lo,hi) in LIMITS.items(): l[k]=min(hi,max(lo,l[k]))
 return validate(p)
def validate(r):
 if not isinstance(r,dict) or not isinstance(r.get("name"),str): raise ValueError("Receita inválida")
 layers=r.get("layers")
 if not isinstance(layers,list) or not 1<=len(layers)<=3: raise ValueError("Use de 1 a 3 camadas.")
 for l in layers:
  if not isinstance(l,dict) or l.get("base") not in BASES: raise ValueError("Base desconhecida.")
  if set(l)!=(set(LIMITS)|{"base"}): raise ValueError("Parâmetros não permitidos.")
  for k,(lo,hi) in LIMITS.items():
   v=l[k]
   if type(v)!=int or not lo<=v<=hi: raise ValueError(f"{k}: fora de {lo}..{hi}")
 return r
def plan(r):
 validate(r)
 return [{"part":i+1,"tone":BASES[l["base"]][0],"bank_msb":BASES[l["base"]][1],"bank_lsb":BASES[l["base"]][2],"program_display":BASES[l["base"]][3],"program_midi":BASES[l["base"]][3]-1, "values":{k:l[k] for k in LIMITS}} for i,l in enumerate(r["layers"])]
def simulated_changes(r):
 return [{"part":p["part"],"tone":p["tone"],"changes":[{"address":f"18 00 {0x20+p['part']-1:02X} {OFFSETS[k]:02X}","value":v+64 if k in ("cutoff","attack","release") else v,"parameter":k} for k,v in p["values"].items()]} for p in plan(r)]
def export(r,path):
 validate(r)
 data={"schema":1,"target":"Roland FA-06/07/08","status":"illustrative_not_hardware_tested","recipe":r,"manual_plan":plan(r),"simulated_parameters":simulated_changes(r)}
 Path(path).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf-8")
def ai_prompt(description):
 return ("Crie uma receita original para Roland FA-06, sem copiar samples nem músicas. "
 "Responda somente JSON com name e layers (1 a 3), e opcionalmente guidance (objeto com strengths, limitations e next_steps, cada um uma lista de textos em português). Explique o que foi reconhecido, o que não pode confirmar e como melhorar a referência. Cada layer deve conter exatamente base, level, cutoff, attack, release, reverb, chorus. "
 f"Bases permitidas: {json.dumps(BASES,ensure_ascii=False)}. Faixas: {LIMITS}. "
 "Cutoff, attack e release são offsets, zero neutro. Não envie comandos MIDI. Pedido: "+description)
