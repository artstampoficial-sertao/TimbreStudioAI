"""Build the original, illustrative recipe catalog from curated reference traits."""
import json
from pathlib import Path
NORD="https://www.nordkeyboards.com/sounds/piano-library/"
YAM="https://usa.yamaha.com/musical-instruments/keyboards/products/synthesizers/cp88-73/features.html"
ROL="https://cdn.roland.com/assets/media/pdf/FA-06_08_SoundList_je01_W.pdf"
RD="https://www.roland.com/br/products/rd-2000_ex/"
WOR="https://sundaysounds.com/blogs/news/piano-ep-pad-patch-sunday-keys"
bases={
 "grand1": ["Full Grand 1",89,64,1], "grand2":["Full Grand 2",89,64,2],
 "deep":["Deep Grand",89,64,4], "bright":["BrightGrand",89,64,5],
 "upright":["UprightPiano",89,64,6], "rock":["Rock Grand",89,64,8],
 "pure73":["'73 Pure",89,64,11], "stage76":["'76 Stage",89,64,12],
 "tine73":["'73 Tine",89,64,15], "felt":["Felt Tine",89,64,17],
 "dyno":["Dyno Tine",89,64,18], "reed":["Pure Reed",89,64,30],
 "dirtyreed":["Dirty Reed",89,64,33], "fm":["FM EP 1",95,72,58],
 "pad":["Soft Pad 1",95,64,42], "jp":["JP-8 Pad 1",95,64,17],
 "strings":["Slow Strings",89,64,92], "egrand":["E.Grand",87,64,8], "saep":["SA EP 1",87,64,16],
}
def layer(base,level=100,cutoff=0,attack=0,release=0,reverb=25,chorus=0):
 return dict(base=base,level=level,cutoff=cutoff,attack=attack,release=release,reverb=reverb,chorus=chorus)
def rec(i,name,brand,kind,reference,character,source,layers,tags,notes=""):
 return dict(id=i,name=name,brand=brand,category=kind,reference=reference,character=character,source=source,layers=layers,tags=tags.split(),notes=notes)
G="Acústico";E="Elétrico";W="Worship"
rows=[
rec("white","Grand Cristal","Nord",G,"White Grand","Brilho delicado, presença e definição",NORD,[layer("grand1",105,8,0,0,25)],"white cristal brilhante nord"),
rec("royal","Grand Natural","Nord",G,"Royal Grand 3D","Equilíbrio e sensação de espaço",NORD,[layer("grand1",102,0,0,0,32)],"royal natural equilibrado nord"),
rec("velvet","Grand Veludo","Nord",G,"Velvet Grand","Som aveludado, suave e cheio",NORD,[layer("deep",100,-8,0,0,31)],"velvet quente suave escuro nord"),
rec("imperial","Grand Imperial Style","Nord",G,"Grand Imperial","Grave amplo, personalidade mais escura",NORD,[layer("deep",101,-5,0,0,24)],"imperial grave escuro nord"),
rec("silver","Grand Prata","Nord",G,"Silver Grand","Agudos definidos e ataque claro",NORD,[layer("bright",100,3,0,0,20)],"silver prata ataque brilho nord"),
rec("feltupright","Upright Íntimo","Nord",G,"Felt Upright / Soft Grand","Ataque delicado e caráter intimista",NORD,[layer("upright",95,-15,0,0,21)],"felt upright intimista oração nord","O FA não possui necessariamente a mesma amostra com feltro."),
rec("astoria","Grand Madeira","Nord",G,"Astoria Grand","Calor, madeira e dinâmica expressiva",NORD,[layer("grand2",100,-5,0,0,20)],"astoria vintage quente nord"),
rec("cfx","Concert Brilhante","Yamaha",G,"CFX (CP/YC)","Grave firme e agudos definidos",YAM,[layer("grand1",106,9,0,0,23)],"cfx yamaha concerto brilhante"),
rec("s700","Studio Expressivo","Yamaha",G,"S700 (S90 ES / CP / YC)","Equilíbrio e presença musical",YAM,[layer("grand2",104,1,0,0,24)],"s700 s90 yamaha expressivo"),
rec("c7","Studio Pop","Yamaha",G,"C7 (CP)","Ataque claro para banda e pop",YAM,[layer("bright",105,6,0,0,15)],"c7 pop banda yamaha"),
rec("bos","Concert Profundo","Yamaha",G,"Bösendorfer Imperial 290 (CP)","Graves ricos e ressonância",YAM,[layer("deep",102,-6,0,0,24)],"bosendorfer imperial yamaha profundo"),
rec("roland","Grand de Palco","Roland",G,"RD-2000 V-Piano / SuperNATURAL","Piano equilibrado de palco",RD,[layer("grand1",108,0,0,0,21)],"roland rd fantom v piano palco","Aproximação: o FA não tem motor V-Piano."),
rec("fa","FA Grand Gospel","Roland",G,"FA Full Grand 1 / BrightGrand","Base interna com presença gospel",ROL,[layer("grand1",108,5,0,0,22)],"fa gospel grand roland"),
rec("stockholm","Tines Redondo","Nord",E,"EP9 Stockholm / MK I","Grave redondo e ataque dinâmico",NORD,[layer("tine73",101,-3,0,0,25,12)],"nord stockholm rhodes tines"),
rec("nefertiti","Vintage Soul","Nord",E,"EP8 Nefertiti MKI","Caráter vintage e ataque em forte",NORD,[layer("stage76",102,4,0,0,18,8)],"nefertiti nord rhodes vintage soul"),
rec("brighttine","Tines Cristal","Nord",E,"EP5 Bright Tines","Tines brilhantes e presença",NORD,[layer("dyno",97,8,0,0,22,18)],"bright tines nord ep5"),
rec("rd73","EP Ballad 73","Yamaha",E,"73 RD / 73 RD Studio","Tines quentes para acompanhar voz",YAM,[layer("pure73",100,-5,0,0,25,14)],"yamaha 73 rd rhodes ballad"),
rec("rd78","EP Chorus 78","Yamaha",E,"78 RD","EP suave com chorus",YAM,[layer("tine73",100,-1,0,0,29,23)],"yamaha 78 rd chorus"),
rec("wurli","Reed Vintage","Yamaha / clássico",E,"Wurlitzer / Wr","Médios presentes, ataque de palheta",YAM,[layer("reed",96,5,0,0,18,5)],"wurlitzer wurli wr reed"),
rec("dx","FM Bell 80s","Nord / Yamaha",E,"DX Full Tines / DX7","Ataque metálico e brilho digital",NORD,[layer("fm",95,5,0,0,32,12)],"dx dx7 fm full tines digital"),
rec("dyno","Dyno Stage","Roland",E,"Dyno Tine / RD style","EP de palco com brilho",ROL,[layer("dyno",100,4,0,0,22,12)],"roland dyno palco"),
rec("cp80","Electric Grand Live","Yamaha",E,"CP80 / CP70","Grand elétrico com ataque firme",YAM,[layer("egrand",100,3,0,0,20,8)],"cp80 cp70 electric grand yamaha"),
rec("mks","Digital Stage EP","Roland",E,"RD-1000 / MKS-20","Personalidade digital clássica de palco",RD,[layer("saep",102,2,0,0,22,12)],"rd1000 mks20 sa ep digital roland"),
rec("german","German Concert Style","Roland",G,"RD-2000 EX German Concert","Grand versátil para solo e banda",RD,[layer("grand2",105,2,0,0,23)],"german concert rd2000 ex fantom roland"),
rec("essential","Essential Upright Style","Roland",G,"RD-2000 EX Essential Upright","Piano vertical íntimo",RD,[layer("upright",97,-4,0,0,26)],"essential upright rd2000 roland"),
rec("soak","Soaking Piano","Worship",W,"Grand + warm pad","Suave, fundo contínuo, oração",WOR,[layer("deep",98,-5,0,0,34),layer("pad",36,-12,18,24,65)],"worship pad soaking oração adoração suave"),
rec("worship","Worship Grand","Worship",W,"Piano + pad","Piano definido, pad estéreo discreto",WOR,[layer("grand1",106,4,0,0,29),layer("pad",39,-8,14,20,58)],"worship pad adoração louvor piano"),
rec("build","Crescendo de Adoração","Worship",W,"Grand + pad analógico + strings","Camadas crescentes para refrão",WOR,[layer("grand1",106,4,0,0,25),layer("jp",42,-7,18,21,55),layer("strings",21,-3,10,14,40)],"worship crescendo refrão strings pad"),
rec("intimate","Oração Íntima","Worship",W,"Upright + gentle pad","Ambiente íntimo e escuro",WOR,[layer("upright",95,-10,0,0,37),layer("pad",29,-15,22,25,60)],"worship oração felt íntima pad"),
rec("epw","EP Atmosphere","Worship",W,"Tines + pad","EP macio e espaço sem encobrir a voz",WOR,[layer("pure73",100,-4,0,0,35,16),layer("pad",35,-12,21,24,62)],"worship rhodes ep pad elétrico"),
rec("triple","Piano EP Pad","Worship",W,"Grand + worship EP + soft pad","Textura harmônica com piano na frente",WOR,[layer("grand1",103,2,0,0,27),layer("tine73",25,-5,0,0,28,12),layer("pad",32,-9,15,22,56)],"worship piano ep pad camada layer"),
rec("gospel","Gospel Live","Worship",W,"Grand brilhante + pad discreto","Presença na banda, pouco reverb no piano",WOR,[layer("bright",108,3,0,0,17),layer("jp",25,-8,12,14,42)],"gospel igreja banda animado louvor worship"),
]
Path(__file__).with_name("catalog.json").write_text(json.dumps({"schema":1,"bases":bases,"recipes":rows},ensure_ascii=False,indent=2),encoding="utf-8")
