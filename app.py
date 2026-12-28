import copy, json, threading, tkinter as tk
from pathlib import Path
from tkinter import ttk, messagebox, filedialog, simpledialog
from concurrent.futures import ThreadPoolExecutor
import core, roland, audio, diagnostic, integration, guidance, audition
class App(tk.Tk):
 def __init__(self):
  super().__init__(); self.title("Timbre Studio AI • v0.3.0"); self.geometry("1130x760"); self.minsize(920,660)
  self.configure(bg="#101828"); self.protocol("WM_DELETE_WINDOW",self.destroy)
  self.executor=ThreadPoolExecutor(max_workers=1); self.midi_busy=False; self.audition_cancel=None; self.guide_result=None; self.guide_generation=0; self.snapshot=None; self.recipe=copy.deepcopy(core.RECIPES[0]); self.visible=[]; self.layer_index=0
  self.bg="#101828"; self.panel="#182537"; self.accent="#83d9e8"
  style=ttk.Style(self); style.theme_use("clam"); style.configure(".",background=self.panel,foreground="#e5edf7",font=("Segoe UI",10)); style.configure("TFrame",background=self.panel); style.configure("TButton",padding=8); style.configure("TCombobox",fieldbackground="#f3f6fa",foreground="#101828"); style.configure("TEntry",fieldbackground="#f3f6fa",foreground="#101828"); style.configure("Treeview",background=self.panel,fieldbackground=self.panel,foreground="#e5edf7",rowheight=27); style.map("Treeview",background=[("selected","#275976")])
  top=tk.Frame(self,bg=self.bg); top.pack(fill="x",padx=22,pady=(18,10))
  tk.Label(top,text="TIMBRE STUDIO AI",font=("Segoe UI",23,"bold"),bg=self.bg,fg="#eff8ff").pack(side="left")
  tk.Label(top,text="PERFIL: ROLAND FA   •   V0.3.0   /   SEM ESCRITA DE TIMBRES",font=("Segoe UI",10),bg=self.bg,fg=self.accent).pack(side="right",pady=8)
  self.tabs=ttk.Notebook(self); self.tabs.pack(fill="both",expand=True,padx=22,pady=(0,12))
  self.status=tk.StringVar(value="Assistente local • Nenhum timbre alterado no instrumento.")
  self.guide=ttk.Frame(self.tabs,padding=16); self.studio=ttk.Frame(self.tabs,padding=14); self.midi=ttk.Frame(self.tabs,padding=20); self.match=ttk.Frame(self.tabs,padding=20); self.listen=ttk.Frame(self.tabs,padding=20)
  for frame,label in [(self.guide,"  Criar timbre  "),(self.studio,"  Biblioteca e editor  "),(self.listen,"  Teste sonoro  "),(self.match,"  Comparar áudio  "),(self.midi,"  Dispositivos  ")]: self.tabs.add(frame,text=label)
  self.build_guide(); self.build_studio(); self.build_midi(); self.build_match(); self.build_audition(); self.filter(); self.load(self.recipe)
  tk.Label(self,textvariable=self.status,bg=self.bg,fg=self.accent,anchor="w").pack(fill="x",padx=22,pady=(0,12))
 def destroy(self):
  if getattr(self,"audition_cancel",None): self.audition_cancel.set()
  self.stop_wav(quiet=True)
  if hasattr(self,"executor"): self.executor.shutdown(wait=False,cancel_futures=True)
  super().destroy()
 def build_guide(self):
  f=self.guide; f.columnconfigure(0,weight=1); f.rowconfigure(4,weight=1)
  ttk.Label(f,text="Qual timbre deseja criar?",font=("Segoe UI",23,"bold")).grid(row=0,column=0,sticky="w")
  self.guide_mode=tk.StringVar(value="description")
  modes=ttk.Frame(f); modes.grid(row=1,column=0,sticky="ew",pady=(12,6))
  for label,value in [("Por descrição","description"),("Por nome / referência","reference"),("Por áudio ou vídeo","media")]:
   ttk.Radiobutton(modes,text=label,value=value,variable=self.guide_mode,command=self.guide_mode_update).pack(side="left",padx=(0,20))
  input_card=ttk.Frame(f,padding=8); input_card.grid(row=2,column=0,sticky="ew")
  self.guide_hint=tk.StringVar(value="Descreva som, brilho, ataque, ambiência e camadas.")
  ttk.Label(input_card,textvariable=self.guide_hint,wraplength=900).pack(anchor="w")
  self.guide_query=tk.StringVar(); self.guide_entry=ttk.Entry(input_card,textvariable=self.guide_query);self.guide_entry.pack(fill="x",pady=(6,8))
  self.guide_entry.bind("<Return>",lambda e:self.run_guide())
  self.guide_file=tk.StringVar();self.guide_start=tk.StringVar(value="0")
  self.filebar=ttk.Frame(input_card); self.filebar.pack(fill="x",pady=(0,5))
  ttk.Button(self.filebar,text="Selecionar WAV ou vídeo",command=self.guide_pick).pack(side="left")
  self.file_label=ttk.Label(self.filebar,text="Nenhum arquivo");self.file_label.pack(side="left",padx=8,fill="x",expand=True)
  ttk.Label(self.filebar,text="Início (s)").pack(side="left",padx=6);ttk.Entry(self.filebar,textvariable=self.guide_start,width=7).pack(side="left")
  self.guide_buttons=ttk.Frame(f); self.guide_buttons.grid(row=3,column=0,sticky="ew",pady=8)
  self.guide_analyze=ttk.Button(self.guide_buttons,text="Analisar e orientar",command=self.run_guide); self.guide_analyze.pack(side="left",padx=(0,5))
  self.guide_open=ttk.Button(self.guide_buttons,text="Abrir proposta no editor",command=self.open_guided,state="disabled");self.guide_open.pack(side="left",padx=5)
  ttk.Button(self.guide_buttons,text="Copiar prompt para IA externa",command=self.guide_prompt).pack(side="left",padx=5)
  ttk.Button(self.guide_buttons,text="Importar JSON da IA",command=self.import_ai).pack(side="left",padx=5)
  body=ttk.Frame(f);body.grid(row=4,column=0,sticky="nsew");body.columnconfigure(0,weight=1);body.rowconfigure(0,weight=1)
  self.guide_out=tk.Text(body,wrap="word",bg="#0d1726",fg="#e5edf7",font=("Segoe UI",11),padx=12,pady=12,borderwidth=0)
  self.guide_out.grid(row=0,column=0,sticky="nsew")
  sc=ttk.Scrollbar(body,command=self.guide_out.yview);sc.grid(row=0,column=1,sticky="ns");self.guide_out.config(yscrollcommand=sc.set)
  for tag,color in [("good","#80d8ae"),("limits","#f5c879"),("actions","#87c9fa")]:self.guide_out.tag_configure(tag,foreground=color,font=("Segoe UI",11,"bold"))
  for v in (self.guide_query,self.guide_file,self.guide_start):v.trace_add("write",lambda *a:self.invalidate_guide())
  self.guide_mode_update()
 def invalidate_guide(self):
  self.guide_generation+=1;self.guide_result=None
  self.guide_open.config(state="disabled")
  self.guide_out.config(state="normal");self.guide_out.delete("1.0","end")
  self.guide_out.insert("end","Analise para receber um diagnóstico personalizado. O assistente local não mede fidelidade nem envia parâmetros ao instrumento.")
  self.guide_out.config(state="disabled")
 def guide_mode_update(self):
  mode=self.guide_mode.get()
  self.guide_hint.set({"description":"Descreva o instrumento, brilho, ataque, ambiência e camadas.",
    "reference":"Informe marca e nome da referência (ex.: Nord White Grand). Busca no catálogo local.",
    "media":"Selecione uma gravação própria/autorizada; escolha o início. Descrição opcional ajuda a escolher a base."}[mode])
  if mode=="media":self.filebar.pack(fill="x",pady=(0,5))
  else:self.filebar.pack_forget()
  self.invalidate_guide()
 def guide_pick(self):
  p=filedialog.askopenfilename(filetypes=[("Áudio WAV ou vídeo","*.wav *.mp4 *.mov *.mkv *.avi *.webm *.m4v"),("Todos os arquivos","*.*")])
  if p:self.guide_file.set(p);self.file_label.config(text=Path(p).name[:65])
 def render_guide(self,r):
  self.guide_result=r
  self.guide_open.config(state="normal" if r["recipe"] else "disabled")
  self.guide_out.config(state="normal");self.guide_out.delete("1.0","end")
  titles={"precisa_de_dados":"PRECISO DE MAIS INFORMAÇÕES","proposta_local":"PROPOSTA LOCAL DISPONÍVEL","revisar_referencia":"REVISE A REFERÊNCIA","referencia_utilizavel":"REFERÊNCIA TECNICAMENTE UTILIZÁVEL","analise_indisponivel":"ANÁLISE INDISPONÍVEL","proposta_externa":"PROPOSTA DE IA EXTERNA"}
  self.guide_out.insert("end",titles.get(r["status"],r["status"])+"\n")
  for key,title in [("good","O QUE ESTÁ BOM"),("limits","LIMITAÇÕES E ATENÇÃO"),("actions","PRÓXIMO PASSO")]:
   if r[key]:
    self.guide_out.insert("end","\n"+title+"\n",key)
    for item in r[key]:self.guide_out.insert("end","• "+item+"\n")
  if r["metrics"]:
   m=r["metrics"];self.guide_out.insert("end",f"\nMedições: RMS {m['rms_dbfs']:.1f} dBFS • pico {m['channel_peak_dbfs']:.1f} dBFS • ataque até pico {m['attack_to_peak_ms']:.0f} ms.\n")
  self.guide_out.config(state="disabled")
 def run_guide(self):
  if str(self.guide_analyze.cget("state"))=="disabled": return
  mode=self.guide_mode.get();desc=self.guide_query.get().strip()
  if mode!="media":
   self.render_guide(guidance.text_report(mode,desc));return
  try:
   start=float(self.guide_start.get().replace(",","."))
   if not self.guide_file.get():raise ValueError("Selecione uma gravação WAV ou vídeo primeiro.")
  except ValueError as e:
   self.render_guide(guidance.report("media","analise_indisponivel",limits=[str(e)],actions=["Informe um início numérico em segundos e selecione um arquivo local."]));return
  self.guide_analyze.config(state="disabled")
  self.guide_out.config(state="normal");self.guide_out.delete("1.0","end");self.guide_out.insert("end","Analisando o trecho localmente…");self.guide_out.config(state="disabled")
  self.guide_generation+=1;generation=self.guide_generation
  future=self.executor.submit(guidance.analyze_media,self.guide_file.get(),start,desc)
  def poll():
   if not future.done():self.after(100,poll);return
   self.guide_analyze.config(state="normal")
   if generation!=self.guide_generation:return
   try:self.render_guide(future.result())
   except Exception as e:self.render_guide(guidance.report("media","analise_indisponivel",limits=[str(e)],actions=["Tente outro trecho ou arquivo WAV PCM 16 bits."]))
  self.after(100,poll)
 def open_guided(self):
  if self.guide_result and self.guide_result["recipe"]:
   self.load(self.guide_result["recipe"]);self.tabs.select(self.studio)
   self.status.set("Proposta carregada. Confira os parâmetros; aplique manualmente e use Teste sonoro.")
 def guide_prompt(self):
  description=self.guide_query.get().strip()
  if not description and not self.guide_result:
   messagebox.showinfo("Referência","Descreva o timbre ou analise um arquivo antes de copiar o prompt.");return
  if self.guide_result:
   description+="\nDiagnóstico local (não corresponde a uma medição de fidelidade):\n"+guidance.format_report(self.guide_result)
   if self.guide_result["metrics"]:description+="\nMétricas: "+json.dumps(self.guide_result["metrics"],ensure_ascii=False)
  self.clipboard_clear();self.clipboard_append(core.ai_prompt(description))
  self.status.set("Prompt copiado. Cole em uma IA externa e importe o JSON de resposta.")
 def build_audition(self):
  f=self.listen; ttk.Label(f,text="Teste sonoro • antes e depois",font=("Segoe UI",22,"bold")).pack(anchor="w")
  ttk.Label(f,text="A mesma cadência, tonalidade e intensidade para comparar o timbre real. Aplique a receita manualmente no teclado primeiro; a reprodução não instala nem altera timbres.",wraplength=850).pack(anchor="w",pady=(8,15))
  choices=ttk.Frame(f);choices.pack(fill="x")
  self.aud_key=tk.StringVar(value="C");self.aud_cad=tk.StringVar(value="I–V–vi–IV");self.aud_bpm=tk.StringVar(value="72");self.aud_vel=tk.StringVar(value="65");self.aud_channels=tk.StringVar(value="1")
  for i,(label,var,values) in enumerate([("Tonalidade",self.aud_key,audition.KEYS),("Cadência",self.aud_cad,tuple(audition.CADENCES)),("BPM",self.aud_bpm,None),("Intensidade (MIDI)",self.aud_vel,None),("Canais (1,2…)",self.aud_channels,None)]):
   ttk.Label(choices,text=label).grid(row=0,column=i,sticky="w",padx=5)
   widget=ttk.Combobox(choices,textvariable=var,values=values,state="readonly",width=15) if values else ttk.Entry(choices,textvariable=var,width=14)
   widget.grid(row=1,column=i,sticky="ew",padx=5)
   choices.columnconfigure(i,weight=1)
   var.trace_add("write",lambda *a:self.audition_preview())
  self.aud_chords=tk.StringVar(value="");ttk.Label(f,textvariable=self.aud_chords,font=("Segoe UI",24,"bold"),wraplength=860).pack(anchor="w",pady=22)
  ports=ttk.Frame(f);ports.pack(fill="x",pady=5)
  ttk.Label(ports,text="Saída MIDI").pack(side="left");self.aud_port=ttk.Combobox(ports,state="readonly",width=55);self.aud_port.pack(side="left",padx=8)
  ttk.Button(ports,text="Listar portas",command=self.audition_ports).pack(side="left")
  buttons=ttk.Frame(f);buttons.pack(anchor="w",pady=12)
  self.aud_play=ttk.Button(buttons,text="▶ Reproduzir no instrumento",command=self.audition_play);self.aud_play.pack(side="left",padx=(0,5))
  self.aud_stop=ttk.Button(buttons,text="■ Parar",command=self.audition_stop,state="disabled");self.aud_stop.pack(side="left",padx=5)
  ttk.Button(buttons,text="Exportar MIDI",command=self.audition_export).pack(side="left",padx=5)
  self.aud_message=tk.StringVar(value="Escolha uma porta musical, reduza o volume e confira o canal da Part desejada.")
  ttk.Label(f,textvariable=self.aud_message,wraplength=850).pack(anchor="w",pady=8)
  ttk.Label(f,text="Escute pelo teclado, placa de áudio ou monitoramento USB/DAW. Sem teclado, exporte o MIDI ou use uma saída de sintetizador virtual disponível — ela não reproduz os timbres do FA. Para piano + pad, escolha os canais MIDI efetivamente usados pelas camadas; não depende do Keyboard Switch físico.",wraplength=850).pack(anchor="w")
  self.audition_preview()
 def audition_plan(self):
  channels=tuple(int(x.strip()) for x in self.aud_channels.get().split(","))
  return audition.make_progression(self.aud_key.get(),self.aud_cad.get(),int(self.aud_bpm.get()),int(self.aud_vel.get()),channels)
 def audition_preview(self):
  if not hasattr(self,"aud_chords"):return
  try:self.aud_chords.set("     →     ".join(x["root"]+x["quality"] for x in self.audition_plan()["chords"]))
  except ValueError:self.aud_chords.set("Confira tonalidade, andamento, intensidade e canais.")
 def audition_ports(self):
  try:
   _,outputs=roland.ports();outputs=[p for p in outputs if diagnostic.port_allowed(p)]
   self.aud_port.config(values=outputs)
   if self.outs.get() in outputs:self.aud_port.set(self.outs.get())
   elif outputs:self.aud_port.current(next((i for i,p in enumerate(outputs) if "FA" in p.upper()),0))
   else:self.aud_message.set("Nenhuma saída musical disponível. Confira o driver ou exporte MIDI.")
  except Exception as e:self.aud_message.set("Não consegui listar saídas: "+str(e))
 def audition_play(self):
  if self.midi_busy:self.aud_message.set("Aguarde a leitura MIDI terminar.");return
  if self.audition_cancel:return
  try:
   p=self.audition_plan();port=self.aud_port.get()
   if not diagnostic.port_allowed(port):raise ValueError("Selecione uma saída MIDI musical.")
   if not messagebox.askyesno("Confirmar teste sonoro","Ouvir a configuração atual em "+port+"? Confira os canais e reduza o volume. Serão enviadas apenas notas MIDI, sem alteração de timbre."):return
   self.stop_wav(quiet=True);self.audition_cancel=threading.Event();self.aud_play.config(state="disabled");self.aud_stop.config(state="normal");self.aud_message.set("Reproduzindo cadência. Ouça o instrumento conectado.")
   future=self.executor.submit(audition.play_hardware,p,port,self.audition_cancel)
   def poll():
    if not future.done():self.after(100,poll);return
    self.audition_cancel=None;self.aud_play.config(state="normal");self.aud_stop.config(state="disabled")
    try:self.aud_message.set("Teste "+future.result()+". Ajuste o timbre e repita com as mesmas configurações.")
    except Exception as e:self.aud_message.set("Não consegui reproduzir: "+str(e))
   self.after(100,poll)
  except Exception as e:self.aud_message.set(str(e))
 def audition_stop(self):
  if self.audition_cancel:self.audition_cancel.set();self.aud_message.set("Interrompendo e liberando notas…")
 def audition_export(self):
  try:
   p=self.audition_plan()
   file=filedialog.asksaveasfilename(defaultextension=".mid",filetypes=[("MIDI","*.mid")])
   if file:audition.write_midi(p,file);self.aud_message.set("Cadência MIDI exportada. Não contém áudio ou timbre.")
  except Exception as e:self.aud_message.set(str(e))
 def build_studio(self):
  s=self.studio; s.columnconfigure(0,weight=2); s.columnconfigure(1,weight=3); s.rowconfigure(2,weight=1)
  ttk.Label(s,text="Descreva o som ou procure pelo nome").grid(row=0,column=0,columnspan=2,sticky="w")
  bar=ttk.Frame(s); bar.grid(row=1,column=0,columnspan=2,sticky="ew",pady=(5,14)); bar.columnconfigure(0,weight=1)
  self.query=tk.StringVar(); ent=ttk.Entry(bar,textvariable=self.query); ent.grid(row=0,column=0,sticky="ew"); ent.bind("<Return>",lambda e:self.suggest())
  ttk.Button(bar,text="Sugerir (regras locais)",command=self.suggest).grid(row=0,column=1,padx=5)
  ttk.Button(bar,text="Copiar prompt para IA",command=self.copy_prompt).grid(row=0,column=2,padx=5)
  ttk.Button(bar,text="Importar JSON da IA",command=self.import_ai).grid(row=0,column=3)
  left=ttk.Frame(s); left.grid(row=2,column=0,sticky="nsew",padx=(0,12)); left.rowconfigure(1,weight=1); left.columnconfigure(0,weight=1)
  self.category=tk.StringVar(value="Todos"); cat=ttk.Combobox(left,textvariable=self.category,values=["Todos","Acústico","Elétrico","Worship"],state="readonly"); cat.grid(row=0,column=0,sticky="ew",pady=(0,8)); cat.bind("<<ComboboxSelected>>",lambda e:self.filter())
  self.tree=ttk.Treeview(left,columns=("name","brand"),show="headings",selectmode="browse"); self.tree.heading("name",text="Receita"); self.tree.heading("brand",text="Referência"); self.tree.column("name",width=150); self.tree.column("brand",width=125); self.tree.grid(row=1,column=0,sticky="nsew"); self.tree.bind("<<TreeviewSelect>>",self.select)
  sb=ttk.Scrollbar(left,command=self.tree.yview); sb.grid(row=1,column=1,sticky="ns"); self.tree.configure(yscrollcommand=sb.set)
  right=ttk.Frame(s); right.grid(row=2,column=1,sticky="nsew")
  self.titlelabel=ttk.Label(right,font=("Segoe UI",20,"bold")); self.titlelabel.pack(anchor="w")
  self.detail=ttk.Label(right,wraplength=490,justify="left"); self.detail.pack(anchor="w",pady=(5,10))
  self.layers=ttk.Combobox(right,state="readonly"); self.layers.pack(fill="x",pady=4); self.layers.bind("<<ComboboxSelected>>",self.change_layer)
  self.base=tk.StringVar(); self.basebox=ttk.Combobox(right,textvariable=self.base,values=list(core.BASES),state="readonly"); self.basebox.pack(fill="x",pady=4); self.basebox.bind("<<ComboboxSelected>>",self.edit_layer)
  self.vars={}; self.value_labels={}; self.loading=False
  captions={"level":"Nível","cutoff":"Brilho / cutoff (offset)","attack":"Ataque (offset)","release":"Release (offset)","reverb":"Reverb send","chorus":"Chorus send"}
  for k,(lo,hi) in core.LIMITS.items():
   row=ttk.Frame(right);row.pack(fill="x",pady=2); ttk.Label(row,text=captions[k],width=24).pack(side="left")
   self.vars[k]=tk.DoubleVar(); self.value_labels[k]=ttk.Label(row,width=5); self.value_labels[k].pack(side="right")
   ttk.Scale(row,from_=lo,to=hi,variable=self.vars[k],command=lambda v,key=k:self.edit_layer()).pack(side="left",fill="x",expand=True,padx=5)
  buttons=ttk.Frame(right); buttons.pack(fill="x",pady=10)
  for caption,cmd in [("+ Camada",self.add_layer),("− Camada",self.del_layer),("Ver plano",self.show_plan),("Exportar JSON",self.export)]: ttk.Button(buttons,text=caption,command=cmd).pack(side="left",padx=2)
  ttk.Label(right,text="As receitas são pontos de partida, não cópias dos timbres de referência. Selecione a base e ajuste o Studio Set no painel do FA.",wraplength=490).pack(anchor="w")
 def filter(self):
  self.tree.delete(*self.tree.get_children()); self.visible=[r for r in core.RECIPES if self.category.get() in ("Todos",r["category"])]
  for r in self.visible:self.tree.insert("","end",iid=r["id"],values=(r["name"],r["reference"]))
 def select(self,event=None):
  s=self.tree.selection()
  if s:self.load(next(r for r in self.visible if r["id"]==s[0]))
 def load(self,r):
  self.recipe=copy.deepcopy(core.validate(r)); self.layer_index=0
  self.titlelabel.config(text=self.recipe["name"]); self.detail.config(text="Referência: "+self.recipe.get("reference","Receita de IA externa")+"\n"+self.recipe.get("character","")+("\n"+self.recipe["notes"] if self.recipe.get("notes") else ""))
  self.refresh_layers(); self.show_layer()
 def refresh_layers(self):
  self.layers.config(values=[f"Parte {i+1} — {core.BASES[l['base']][0]}" for i,l in enumerate(self.recipe["layers"])]); self.layers.current(self.layer_index)
 def show_layer(self):
  self.loading=True; l=self.recipe["layers"][self.layer_index];self.base.set(l["base"])
  for k,v in self.vars.items(): v.set(l[k]);self.value_labels[k].config(text=str(l[k]))
  self.loading=False
 def edit_layer(self,event=None):
  if self.loading:return
  l=self.recipe["layers"][self.layer_index]; l["base"]=self.base.get()
  for k,v in self.vars.items(): l[k]=round(v.get());self.value_labels[k].config(text=str(l[k]))
  self.refresh_layers()
 def change_layer(self,event=None): self.layer_index=self.layers.current();self.show_layer()
 def add_layer(self):
  if len(self.recipe["layers"])>=3:return
  self.recipe["layers"].append(dict(base="pad",level=32,cutoff=-10,attack=15,release=20,reverb=55,chorus=0));self.layer_index=len(self.recipe["layers"])-1;self.refresh_layers();self.show_layer()
 def del_layer(self):
  if len(self.recipe["layers"])<=1:return
  self.recipe["layers"].pop(self.layer_index);self.layer_index=0;self.refresh_layers();self.show_layer()
 def suggest(self):
  query=self.query.get().strip()
  if not query:return
  self.load(core.adapt(core.recommend(query)[0],query));self.status.set("Sugestão local por palavras-chave; não é uma consulta automatizada a um modelo.")
 def copy_prompt(self):
  self.clipboard_clear();self.clipboard_append(core.ai_prompt(self.query.get() or self.recipe["name"]));self.status.set("Prompt copiado. Cole no seu assistente de IA e importe o JSON retornado.")
 def import_ai(self):
  try:
   txt=simpledialog.askstring("Receita de IA externa","Cole o JSON (sem cercas de código):",parent=self)
   if txt:
    recipe=json.loads(txt);self.load(recipe);self.guide_generation+=1
    self.render_guide(guidance.external_report(recipe));self.tabs.select(self.guide)
  except Exception as e:messagebox.showerror("Receita rejeitada",str(e))
 def export(self):
  p=filedialog.asksaveasfilename(defaultextension=".json",filetypes=[("Receita JSON","*.json")])
  if p:core.export(self.recipe,p);self.status.set("Receita exportada; nenhum comando enviado.")
 def show_plan(self):
  dlg=tk.Toplevel(self);dlg.title("Plano manual / simulação");dlg.geometry("640x485"); out=tk.Text(dlg,wrap="word");out.pack(fill="both",expand=True)
  out.insert("1.0","SIMULAÇÃO. Nenhum parâmetro será escrito. Configure manualmente as Parts e Keyboard Switch no Studio Set.\n\n"+json.dumps(core.plan(self.recipe),ensure_ascii=False,indent=2));out.config(state="disabled")
 def build_midi(self):
  f=self.midi;ttk.Label(f,text="Diagnóstico FA • identificação e leitura",font=("Segoe UI",18,"bold")).pack(anchor="w")
  ttk.Label(f,text="Escolha as portas musicais (não DAW/CTRL). Identifica FA-06, 07 ou 08 e usa somente RQ1. Pode ler Part, zona, EQ e os blocos de SN-A.",wraplength=800).pack(anchor="w",pady=8)
  self.ins=ttk.Combobox(f,state="readonly",width=65);self.outs=ttk.Combobox(f,state="readonly",width=65)
  for label,c in [("Entrada MIDI",self.ins),("Saída MIDI",self.outs)]:ttk.Label(f,text=label).pack(anchor="w");c.pack(anchor="w",pady=(3,7))
  bar=ttk.Frame(f);bar.pack(anchor="w");ttk.Label(bar,text="Part").pack(side="left");self.part=tk.IntVar(value=1);ttk.Spinbox(bar,from_=1,to=16,textvariable=self.part,width=5).pack(side="left",padx=5)
  self.allparts=tk.BooleanVar(value=False);ttk.Checkbutton(bar,text="Ler as 16 partes",variable=self.allparts).pack(side="left",padx=8)
  self.deep=tk.BooleanVar(value=True);ttk.Checkbutton(bar,text="Detalhes SN-A",variable=self.deep).pack(side="left",padx=8)
  act=ttk.Frame(f);act.pack(anchor="w",pady=8)
  self.midibuttons=[]
  for label,cmd in [("Listar portas",self.list_ports),("Simular",self.mock_read),("Ler FA real",self.real_read),("Abrir JSON FA Editor",self.open_editor),("Comparar receita",self.diff),("Salvar leitura",self.save_read)]:
   b=ttk.Button(act,text=label,command=cmd);b.pack(side="left",padx=3);self.midibuttons.append(b)
  self.midilog=tk.Text(f,height=14,wrap="word",bg="#0d1726",fg="#cfeaf5");self.midilog.pack(fill="both",expand=True)
 def log(self,val): self.midilog.delete("1.0","end");self.midilog.insert("1.0",val)
 def list_ports(self):
  try:
   i,o=roland.ports();i=[x for x in i if diagnostic.port_allowed(x)];o=[x for x in o if diagnostic.port_allowed(x)]
   self.ins.config(values=i);self.outs.config(values=o)
   if i:self.ins.current(next((n for n,x in enumerate(i) if "FA" in x.upper()),0))
   if o:self.outs.current(next((n for n,x in enumerate(o) if "FA" in x.upper()),0))
   self.log(f"Entradas: {i}\nSaídas: {o}")
  except Exception as e:self.log(f"Instale requirements.txt e driver oficial. {e}")
 def selected_parts(self):
  return list(range(1,17)) if self.allparts.get() else [self.part.get()]
 def mock_read(self):
  try:self.snapshot=diagnostic.mock_snapshot(self.selected_parts());self.log("SIMULAÇÃO\n"+json.dumps(self.snapshot,ensure_ascii=False,indent=2))
  except Exception as e:self.log(str(e))
 def real_read(self):
  if self.audition_cancel:self.log("Pare o teste sonoro antes de ler o FA.");return
  try:
   a,b=self.ins.get(),self.outs.get(); parts=self.selected_parts()
   if not diagnostic.port_allowed(a) or not diagnostic.port_allowed(b): raise ValueError("Selecione entrada e saída do FA.")
   for p in parts: roland.address(p)
   if not messagebox.askyesno("Leitura física","Enviar somente identidade e solicitações de leitura ao par selecionado? A leitura de 16 partes pode demorar. Não mude o Studio Set durante a leitura."):return
   for w in self.midibuttons:w.config(state="disabled")
   self.midi_busy=True;self.log("Aguardando resposta...")
   future=self.executor.submit(diagnostic.hardware_snapshot,a,b,parts,self.deep.get())
   def poll():
    if not future.done():self.after(100,poll);return
    self.midi_busy=False
    for w in self.midibuttons:w.config(state="normal")
    try:
     self.snapshot=future.result();self.log("Resposta FA válida\n"+json.dumps(self.snapshot,ensure_ascii=False,indent=2))
    except Exception as e:self.snapshot=None;self.log(str(e))
   self.after(100,poll)
  except Exception as e:self.log(str(e))
 def open_editor(self):
  p=filedialog.askopenfilename(filetypes=[("Projeto FA Editor JSON","*.json")])
  if not p:return
  try:
   with open(p,encoding="utf-8") as f:self.snapshot=integration.faeditor_summary(json.load(f))
   self.log("Leitura offline (nenhum dado MIDI)\n"+json.dumps(self.snapshot,ensure_ascii=False,indent=2))
  except Exception as e:self.log(str(e))
 def diff(self):
  if self.snapshot is None:self.log("Faça uma leitura real, simulada ou abra um projeto FA Editor.");return
  try:self.log("PLANO DE COMPARAÇÃO (sem escrita)\n"+json.dumps(integration.diff_recipe(self.recipe,self.snapshot),ensure_ascii=False,indent=2))
  except Exception as e:self.log(str(e))
 def save_read(self):
  if self.snapshot is None:self.log("Nenhuma leitura disponível.");return
  p=filedialog.asksaveasfilename(defaultextension=".json",filetypes=[("Diagnóstico JSON","*.json")])
  if p:
   try:diagnostic.save_snapshot(self.snapshot,p);self.status.set("Diagnóstico exportado, sem escrita MIDI.")
   except Exception as e:messagebox.showerror("Diagnóstico",str(e))
 def build_match(self):
  f=self.match;ttk.Label(f,text="Tone Match • análise inicial",font=("Segoe UI",18,"bold")).pack(anchor="w")
  ttk.Label(f,text="Use gravações suas/autorizadas, WAV PCM 16 bits, de notas isoladas e com mesma nota, força e duração. Análise local dos primeiros 12 segundos; ainda não ajusta o teclado.",wraplength=850).pack(anchor="w",pady=10)
  self.metrics={};self.wav_paths={};bar=ttk.Frame(f);bar.pack(anchor="w")
  ttk.Button(bar,text="Selecionar referência",command=lambda:self.pick_audio("referência")).pack(side="left",padx=5);ttk.Button(bar,text="Selecionar gravação FA",command=lambda:self.pick_audio("FA")).pack(side="left",padx=5)
  hearing=ttk.Frame(f);hearing.pack(anchor="w",pady=(10,0))
  ttk.Button(hearing,text="▶ Ouvir referência",command=lambda:self.play_wav("referência")).pack(side="left",padx=5)
  ttk.Button(hearing,text="▶ Ouvir gravação FA",command=lambda:self.play_wav("FA")).pack(side="left",padx=5)
  ttk.Button(hearing,text="■ Parar áudio",command=self.stop_wav).pack(side="left",padx=5)
  ttk.Label(f,text="Reprodução dos arquivos importados pelo Windows; a captação do áudio do instrumento ainda é externa.",wraplength=850).pack(anchor="w",pady=7)
  self.audioout=tk.Text(f,bg="#0d1726",fg="#cfeaf5",wrap="word");self.audioout.pack(fill="both",expand=True,pady=15)
 def play_wav(self,key):
  try:
   if self.audition_cancel:raise ValueError("Pare a cadência no teclado antes de ouvir o WAV.")
   file=self.wav_paths.get(key)
   if not file:raise ValueError("Importe um WAV válido nesta seção antes de ouvir.")
   import winsound
   winsound.PlaySound(file,winsound.SND_FILENAME|winsound.SND_ASYNC|winsound.SND_NODEFAULT)
   self.status.set("Reproduzindo WAV importado: "+key+". Não é uma simulação do timbre.")
  except ImportError:messagebox.showinfo("Áudio","A reprodução WAV desta versão está disponível no Windows.")
  except Exception as e:messagebox.showerror("Áudio",str(e))
 def stop_wav(self,quiet=False):
  try:
   import winsound
   winsound.PlaySound(None,0)
   if not quiet:self.status.set("Reprodução de WAV interrompida.")
  except ImportError:
   if not quiet:messagebox.showinfo("Áudio","Reprodução WAV disponível no Windows.")
  except Exception as e:
   if not quiet:messagebox.showerror("Áudio",str(e))
 def pick_audio(self,key):
  p=filedialog.askopenfilename(filetypes=[("WAV PCM","*.wav")])
  if not p:return
  try:
   result=guidance.analyze_media(p)
   self.metrics.pop(key,None);self.wav_paths.pop(key,None)
   self.audioout.delete("1.0","end");self.audioout.insert("1.0",key.upper()+"\n"+guidance.format_report(result))
   if result["metrics"]: self.metrics[key]=result["metrics"];self.wav_paths[key]=p
   if len(self.metrics)==2:
    try:
     diff=audio.compare(self.metrics["referência"],self.metrics["FA"])
     explanation="\n\nDIFERENÇAS FA − REFERÊNCIA (indicadores, não fidelidade):\n"+json.dumps(diff,ensure_ascii=False,indent=2)+"\nCompare notas, força, pedais e ganho iguais; brilho é uma aproximação, não diagnóstico do filtro."
    except ValueError as e:explanation="\n\n"+str(e)
    self.audioout.insert("end",explanation)
  except Exception as e:messagebox.showerror("WAV",str(e))
if __name__=="__main__": App().mainloop()
