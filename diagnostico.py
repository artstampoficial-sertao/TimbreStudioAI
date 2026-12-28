"""CLI, cabe em uma janela PowerShell. Apenas leitura."""
import argparse,json
import diagnostic,roland
def main():
    ap=argparse.ArgumentParser(description="Diagnóstico FA-06/07/08; somente leitura")
    ap.add_argument("--ports",action="store_true")
    ap.add_argument("--simulate",action="store_true")
    ap.add_argument("--input");ap.add_argument("--output")
    ap.add_argument("--part",type=int);ap.add_argument("--save")
    ap.add_argument("--no-deep",action="store_true")
    a=ap.parse_args()
    if a.ports: print(json.dumps(roland.ports(),ensure_ascii=False,indent=2)); return
    parts=[a.part] if a.part else list(range(1,17))
    if a.simulate: r=diagnostic.mock_snapshot(parts)
    elif a.input and a.output: r=diagnostic.hardware_snapshot(a.input,a.output,parts,not a.no_deep)
    else: ap.error("Use --simulate ou especifique --input e --output.")
    if a.save: diagnostic.save_snapshot(r,a.save)
    print(json.dumps(r,ensure_ascii=False,indent=2))
if __name__=="__main__": main()
