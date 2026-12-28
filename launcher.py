"""Windows entry point and offline smoke test. Never opens a hardware MIDI port."""
import argparse
import json
from pathlib import Path
import sys
import traceback


def self_test(report, with_gui=False):
    result = {"ok": False, "frozen": bool(getattr(sys, "frozen", False)),
              "hardware_access": False}
    try:
        import tkinter as tk
        import mido
        import mido.backends.rtmidi
        import rtmidi
        import app
        import core
        import diagnostic
        import integration
        import guidance
        import audition
        mido.set_backend("mido.backends.rtmidi")
        apis = rtmidi.get_compiled_api()
        if sys.platform == "win32" and rtmidi.API_WINDOWS_MM not in apis:
            raise RuntimeError("Backend MIDI WinMM ausente")
        if not core.RECIPES:
            raise RuntimeError("Catálogo de fábrica não encontrado")
        for recipe in core.RECIPES:
            core.validate(recipe)
        snapshot = diagnostic.mock_snapshot([1])
        if len(snapshot["parts"]) != 1:
            raise RuntimeError("Diagnóstico de simulação incompleto")
        diff = integration.diff_recipe(core.RECIPES[0], snapshot)
        if diff["status"] != "preview_only":
            raise RuntimeError("Plano de comparação não está em simulação")
        guided = guidance.text_report("reference", "Nord White Grand")
        if guided["recipe"]["id"] != "white" or not guided["actions"]:
            raise RuntimeError("Assistente de referência indisponível")
        p = audition.make_progression()
        if [c["root"]+c["quality"] for c in p["chords"]] != ["C","G","Am","F"]:
            raise RuntimeError("Cadência local inválida")
        result["guidance"] = result["audition"] = "ok"
        result.update(catalog_count=len(core.RECIPES), midi_backend="rtmidi",
                      midi_apis=apis, tk_version=tk.TkVersion, simulator="ok")
        if with_gui:
            root = app.App()
            try:
                root.withdraw()
                root.update_idletasks()
                if len(root.tree.get_children()) != len(core.RECIPES):
                    raise RuntimeError("Catálogo não carregado na interface")
                root.guide_mode.set("reference")
                root.guide_mode_update()
                root.guide_query.set("Nord White Grand")
                root.run_guide()
                if not root.guide_result or root.guide_result["recipe"]["id"] != "white":
                    raise RuntimeError("Ação de análise de referência não funcionou")
                root.open_guided()
                if root.recipe["id"] != "white" or len(root.audition_plan()["events"]) != 32:
                    raise RuntimeError("Ação guiada ou teste sonoro não carregou")
                root.aud_key.set("D")
                if "Bm" not in root.aud_chords.get():
                    raise RuntimeError("Alteração de tonalidade não atualizou o visor")
            finally:
                root.destroy()
            result["gui"] = "ok"
        result["ok"] = True
    except Exception:
        result["error"] = traceback.format_exc()
    Path(report).write_text(json.dumps(result, indent=2, ensure_ascii=False),
                            encoding="utf-8")
    return 0 if result["ok"] else 1


def main():
    parser = argparse.ArgumentParser(description="Timbre Studio AI")
    parser.add_argument("--self-test", metavar="REPORT")
    parser.add_argument("--gui", action="store_true", help="Inclui o teste Tk no self-test")
    args = parser.parse_args()
    if args.self_test:
        return self_test(args.self_test, args.gui)
    import app
    app.App().mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
