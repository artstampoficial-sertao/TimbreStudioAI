"""Offline differential plan based on a read-only snapshot. Nothing sent to MIDI."""
import core

def diff_recipe(recipe,snapshot):
    desired=core.plan(recipe)
    active={p["part"]:p for p in snapshot.get("parts",[])}
    changes=[]; warnings=[]
    for target in desired:
        idx=target["part"]; cur=active.get(idx)
        if not cur:
            warnings.append(f"Part {idx} não lida; selecione-a antes de editar.")
            continue
        same=(cur["bank_msb"],cur["bank_lsb"],cur["program_display"])==(target["bank_msb"],target["bank_lsb"],target["program_display"])
        if not same:
            warnings.append(f"Part {idx}: primeiro selecione manualmente {target['tone']} e releia; valores do Tone atual não servem de base.")
        changes.append(dict(part=idx,tone=target["tone"],base_matches=same,parameters=[dict(parameter=k,before=cur.get(k),after=v) for k,v in target["values"].items() if cur.get(k)!=v],keyboard_on=cur.get("zone",{}).get("keyboard_on")))
    for idx,p in active.items():
        if idx>len(desired) and p.get("zone",{}).get("keyboard_on"):
            warnings.append(f"Part {idx} extra ativa no teclado; confira se deve permanecer. Não será desativada automaticamente.")
    return {"status":"preview_only","snapshot_source":snapshot.get("source"),"changes":changes,"warnings":warnings}

def faeditor_summary(project):
    """Interpret only typed Studio Set fields of a user-supplied FA Editor library JSON.
    No library blobs decoded or files generated for import into hardware."""
    if not isinstance(project,dict): raise ValueError("Projeto FA Editor inválido")
    s=project.get("studioSet")
    if not isinstance(s,dict) or not isinstance(s.get("parts"),list) or len(s["parts"])!=16:
        raise ValueError("Esperado um studioSet com 16 Parts.")
    result={"schema":2,"source":"faeditor_json_offline","parts":[],"warnings":["Offsets específicos de timbre não estão nos campos tipados. Arquivos brutos não foram alterados."]}
    for idx,p in enumerate(s["parts"],1):
        if not isinstance(p,dict): raise ValueError("Part inválida.")
        for k in ("bankMsb","bankLsb","program","level","chorusSend","reverbSend"):
            if type(p.get(k))!=int or not 0<=p[k]<=127: raise ValueError(f"Campo inválido: {k}, Part {idx}.")
        if type(p.get("keyboardSwitch"))!=bool: raise ValueError("KeyboardSwitch inválido.")
        result["parts"].append(dict(part=idx,bank_msb=p["bankMsb"],bank_lsb=p["bankLsb"],program_display=p["program"]+1,level=p["level"],chorus=p["chorusSend"],reverb=p["reverbSend"],zone={"keyboard_on":p["keyboardSwitch"]}))
    return result
