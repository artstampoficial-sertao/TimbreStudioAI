"""Grounded, local advisory reports. A report is not an AI confidence score."""
from pathlib import Path
import math
import shutil
import struct
import subprocess
import tempfile
import wave
import audio
import core

GENERIC = set("piano grand concerto concert keyboard teclado nord yamaha roland korg timbre som modelo marca estilo electric acoustic acustico eletrico palco".split())
QUALITIES = set("brilhante brilho escuro suave quente aveludado ambiente ambiencia seco seca pad worship adoracao louvor gospel felt rhodes tines vintage pop ataque release definido profundo cristal".split())
VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v"}

def report(mode, status, good=(), limits=(), actions=(), recipe=None, metrics=None):
    return dict(mode=mode, status=status, good=list(good), limits=list(limits),
                actions=list(actions), recipe=recipe, metrics=metrics)

def text_report(mode, description):
    if mode not in ("description", "reference"):
        raise ValueError("Modo de texto inválido.")
    tokens = core.tokens(description)
    if not tokens:
        return report(mode, "precisa_de_dados", limits=["A descrição está vazia."],
                      actions=["Diga o tipo de instrumento, a referência ou o caráter sonoro que procura."])
    ranked = core.recommend(description)
    selected = ranked[0]
    specific = core.tokens(selected["reference"]) - GENERIC
    specific |= (core.tokens(" ".join(selected["tags"])) - GENERIC - QUALITIES)
    named = tokens & specific
    known = tokens & (core.tokens(" ".join(
        [r["name"]+" "+r["reference"]+" "+r["brand"]+" "+r["category"]+" "+" ".join(r["tags"])
         for r in ranked])) | QUALITIES | {"piano","teclado"})
    limits = ["Consulta ao catálogo local; pesquisa na internet e IA automática ainda não integradas.",
              "A receita é uma aproximação com bases do Roland FA, não uma cópia da amostra original."]
    good = []
    if mode == "reference" and not named:
        return report(mode, "precisa_de_dados", limits=["Não foi identificado um modelo de referência específico no catálogo."]+limits,
                      actions=["Informe marca e nome do timbre/modelo (ex.: Nord White Grand).",
                               "Se não estiver no catálogo, acrescente uma descrição do som ou importe uma gravação."])
    if not known:
        return report(mode, "precisa_de_dados", limits=["Não encontrei características reconhecíveis no catálogo."]+limits,
                      actions=["Diga se é piano acústico, elétrico, pad ou combinação; descreva brilho, ataque e ambiente."])
    if named:
        good.append("Termos específicos encontrados na referência: "+", ".join(sorted(named))+".")
    else:
        good.append("Características conhecidas: "+", ".join(sorted(known))+".")
    candidate = core.adapt(selected, description)
    good.append("Ponto de partida selecionado: "+candidate["name"]+" ("+selected["reference"]+").")
    actions = ["Abra a proposta no editor, confira as camadas e compare no teclado.",
               "Para refinar com IA externa, copie o prompt com este diagnóstico; importe somente o JSON resultante."]
    if not tokens & QUALITIES:
        limits.append("O caráter desejado ainda está pouco definido.")
        actions.insert(0, "Diga se quer som mais brilhante, aveludado, seco ou ambiente; informe se deseja pad.")
    if mode == "description" and not named and len(known) <= 1:
        limits.append("Descrição genérica; a seleção não identifica um timbre específico.")
    return report(mode, "proposta_local", good, limits, actions, candidate)

def media_quality(metrics):
    good, limits, actions = [], [], []
    if metrics["analyzed_seconds"] >= 1:
        good.append(f"Trecho analisado: {metrics['analyzed_seconds']:.1f} s.")
    else:
        limits.append("Trecho muito curto para avaliar sustentação e release.")
        actions.append("Selecione ou grave pelo menos 2 segundos; deixe a nota soar.")
    if metrics["sample_rate"] >= 32000:
        good.append(f"Taxa de amostragem: {metrics['sample_rate']} Hz.")
    else:
        limits.append("Taxa de amostragem baixa; pode ocultar detalhes dos agudos.")
        actions.append("Prefira uma gravação original em 44,1 ou 48 kHz.")
    if metrics["near_clip_percent"] >= .1:
        limits.append(f"Saturação digital possível: {metrics['near_clip_percent']:.2f}% das amostras próximas ao limite.")
        actions.append("Reduza o ganho de entrada e grave novamente sem distorção.")
    else:
        good.append("Não há concentração significativa de amostras próximas ao limite digital.")
    if metrics["channel_peak_dbfs"] < -24 or metrics["rms_dbfs"] < -40:
        limits.append("Sinal baixo; ruído pode dominar partes do áudio.")
        actions.append("Aproxime a fonte ou ajuste o ganho na interface sem provocar saturação.")
    else:
        good.append("Nível medido suficiente para uma primeira leitura.")
    if metrics["leading_quiet_ms"] >= 1500:
        limits.append("Há um trecho inicial longo de nível baixo.")
        actions.append("Escolha o instante em que a nota começa e analise novamente.")
    if metrics["truncated"]:
        limits.append("A análise cobre somente os 12 segundos a partir do início escolhido.")
        actions.append("Mude o início para analisar outro trecho relevante.")
    concern = bool(limits)
    limits.append("Estas métricas não identificam o piano, instrumentos misturados, reverberação externa ou ruído com segurança; não medem fidelidade.")
    actions.append("Use notas próprias/autorizadas, isoladas, mesma altura, intensidade e pedal; se possível, conexão de áudio direta.")
    return report("media", "revisar_referencia" if concern else "referencia_utilizavel",
                  good, limits, actions, metrics=metrics)

def video_metrics(path, start):
    executable = shutil.which("ffmpeg")
    if not executable:
        raise ValueError("FFmpeg não encontrado. Instale-o separadamente e adicione ao PATH, ou exporte o trecho para WAV PCM 16 bits.")
    if not math.isfinite(start) or start < 0:
        raise ValueError("Início do trecho inválido.")
    # Restrict inputs to local files and a short extraction. No downloader, shell or URLs.
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder)/"ref.wav"
        args = [executable, "-nostdin", "-hide_banner", "-loglevel", "error",
                "-protocol_whitelist", "file,pipe", "-ss", str(start), "-i", str(path),
                "-map", "0:a:0", "-t", "12", "-vn", "-ac", "2", "-c:a", "pcm_s16le",
                "-y", str(out)]
        kwargs = {"capture_output":True, "timeout":45, "check":False}
        if hasattr(subprocess, "CREATE_NO_WINDOW"):
            kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
        try:
            result = subprocess.run(args, **kwargs)
        except subprocess.TimeoutExpired:
            raise ValueError("A extração demorou demais. Tente um vídeo menor ou exporte um WAV.") from None
        if result.returncode or not out.is_file():
            raise ValueError("Não consegui extrair o primeiro áudio do vídeo. Confira se existe uma faixa de áudio acessível ou converta o trecho para WAV.")
        metrics = audio.analyze(out)
        metrics["start_seconds"] = start
        metrics["video_extracted"] = True
        # Extraction is bounded independently of the true video duration.
        metrics.pop("file_seconds",None)
        metrics["truncated"] = metrics["analyzed_seconds"] >= 11.9
        return metrics

def analyze_media(filename, start=0, description=""):
    try:
        path = Path(filename).expanduser()
        if not path.is_file():
            raise ValueError("Selecione um arquivo local existente.")
        if path.suffix.lower() == ".wav":
            metrics = audio.analyze(path, start)
        elif path.suffix.lower() in VIDEO_EXTENSIONS:
            metrics = video_metrics(path.resolve(), start)
        else:
            raise ValueError("Formato não suportado. Use WAV PCM 16 bits ou um vídeo MP4, MOV, MKV, AVI, WEBM, M4V.")
        result = media_quality(metrics)
        if metrics.get("video_extracted"):
            result["limits"].append("O primeiro áudio do vídeo foi convertido em PCM estéreo para medir o trecho; isso não isola o instrumento nem recupera detalhes perdidos.")
        if description.strip():
            suggested = text_report("description", description)
            result["good"] += suggested["good"]
            result["limits"] += suggested["limits"]
            result["actions"] += suggested["actions"]
            if result["status"] == "referencia_utilizavel":
                result["recipe"] = suggested["recipe"]
            elif suggested["recipe"]:
                result["limits"].append("A proposta automática foi retida até corrigir os sinais técnicos; a descrição ainda pode ser testada separadamente.")
        else:
            result["actions"].append("Descreva o instrumento e o caráter procurado; as métricas isoladas não determinam uma receita de timbre.")
        return result
    except (OSError, ValueError, EOFError, wave.Error, struct.error) as exc:
        return report("media", "analise_indisponivel", limits=[str(exc)],
                      actions=["Verifique o arquivo e o trecho escolhido; tente uma gravação WAV PCM 16 bits de notas isoladas."])

def external_report(recipe):
    core.validate(recipe)
    commentary = recipe.get("guidance")
    source = commentary if isinstance(commentary,dict) else {}
    def items(key):
        value = source.get(key)
        return [x[:400] for x in value[:6] if isinstance(x,str)] if isinstance(value,list) else []
    return report("external", "proposta_externa",
                  ["Receita validada: parâmetros e bases permitidos."]+items("strengths"),
                  ["Comentários da IA externa não são medições confirmadas. Nenhum timbre foi escrito no teclado."]+items("limitations"),
                  items("next_steps")+["Confira o plano e teste a configuração efetiva no instrumento."], recipe)

def format_report(r):
    lines = [r["status"].replace("_"," ").upper()]
    for title, group in [("O QUE ESTÁ BOM",r["good"]),("LIMITAÇÕES / ATENÇÃO",r["limits"]),("PRÓXIMOS PASSOS",r["actions"])]:
        lines += ["", title] + ["• "+x for x in group] if group else []
    return "\n".join(lines)
