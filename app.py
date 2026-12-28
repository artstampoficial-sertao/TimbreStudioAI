import copy, json, tkinter as tk
from tkinter import ttk, messagebox, filedialog, simpledialog
from concurrent.futures import ThreadPoolExecutor
import core, roland, audio, diagnostic, integration
class App(tk.Tk):
 def __init__(self):
  super().__init__(); self.title("Timbre Studio AI | FA-06 • v0.2.1"); self.geometry("1130x760"); self.minsize(920,660)
  self.configure(bg="#101828"); self.protocol("WM_DELETE_WINDOW",self.destroy)
  self.executor=ThreadPoolExecutor(max_workers=1); self.snapshot=None; self.recipe=copy.deepcopy(core.RECIPES[0]); self.visible=[]; self.layer_index=0
  self.bg="#101828"; self.panel="#182537"; self.accent="#83d9e8"
  style=ttk.Style(self); style.theme_use("clam"); style.configure(".",background=self.panel,foreground="#e5edf7",font=("Segoe UI",10)); style.configure("TFrame",background=self.panel); style.configure("TButton",padding=8); style.configure("TCombobox",fieldbackground="#f3f6fa",foreground="#101828"); style.configure("TEntry",fieldbackground="#f3f6fa",foreground="#101828"); style.configure("Treeview",background=self.panel,fieldbackground=self.panel,foreground="#e5edf7",rowheight=27); style.map("Treeview",background=[("selected","#275976")])
  top=tk.Frame(self,bg=self.bg); top.pack(fill="x",padx=22,pady=(18,10))
  tk.Label(top,text="TIMBRE STUDIO AI",font=("Segoe UI",23,"bold"),bg=self.bg,fg="#eff8ff").pack(side="left")
  tk.Label(top,text="ROLAND FA-06 / 07 / 08   •   V0.2.1   /   SEM ESCRITA MIDI",font=("Segoe UI",10),bg=self.bg,fg=self.accent).pack(side="right",pady=8)
  self.tabs=ttk.Notebook(self); self.tabs.pack(fill="both",expand=True,padx=22,pady=(0,12))
  self.studio=ttk.Frame(self.tabs,padding=14); self.midi=ttk.Frame(self.tabs,padding=20); self.match=ttk.Frame(self.tabs,padding=20)
  for frame,label in [(self.studio,"  Biblioteca e criação  "),(self.midi,"  Conexão MIDI  "),(self.match,"  Análise de WAV  ")]: self.tabs.add(frame,text=label)
  self.build_studio(); self.build_midi(); self.build_match(); self.filter(); self.load(self.recipe)
  self.status=tk.StringVar(value="Simulação • Nenhum dado enviado ao instrumento.")
  tk.Label(self,textvariable=self.status,bg=self.bg,fg=self.accent,anchor="w").pack(fill="x",padx=22,pady=(0,12))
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
   if txt:self.load(json.loads(txt))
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
  try:
   a,b=self.ins.get(),self.outs.get(); parts=self.selected_parts()
   if not diagnostic.port_allowed(a) or not diagnostic.port_allowed(b): raise ValueError("Selecione entrada e saída do FA.")
   for p in parts: roland.address(p)
   if not messagebox.askyesno("Leitura física","Enviar somente identidade e solicitações de leitura ao par selecionado? A leitura de 16 partes pode demorar. Não mude o Studio Set durante a leitura."):return
   for w in self.midibuttons:w.config(state="disabled")
   self.log("Aguardando resposta...")
   future=self.executor.submit(diagnostic.hardware_snapshot,a,b,parts,self.deep.get())
   def poll():
    if not future.done():self.after(100,poll);return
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
  self.metrics={};bar=ttk.Frame(f);bar.pack(anchor="w")
  ttk.Button(bar,text="Selecionar referência",command=lambda:self.pick_audio("referência")).pack(side="left",padx=5);ttk.Button(bar,text="Selecionar gravação FA",command=lambda:self.pick_audio("FA")).pack(side="left",padx=5)
  self.audioout=tk.Text(f,bg="#0d1726",fg="#cfeaf5",wrap="word");self.audioout.pack(fill="both",expand=True,pady=15)
 def pick_audio(self,key):
  p=filedialog.askopenfilename(filetypes=[("WAV PCM","*.wav")])
  if not p:return
  try:
   self.metrics[key]=audio.analyze(p); data=dict(self.metrics)
   if len(data)==2:data["diferenças FA menos referência"]=audio.compare(data["referência"],data["FA"])
   self.audioout.delete("1.0","end");self.audioout.insert("1.0",json.dumps(data,ensure_ascii=False,indent=2))
  except Exception as e:messagebox.showerror("WAV",str(e))
if __name__=="__main__": App().mainloop()
