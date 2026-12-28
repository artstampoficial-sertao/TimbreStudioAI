"""Carry license notices for the bundled runtime and installed dependencies."""
from importlib.metadata import distributions
from pathlib import Path
import shutil
import sys

dest = Path("dist/TimbreStudioAI/third-party-licenses")
dest.mkdir(parents=True, exist_ok=True)
for dist in distributions():
    name = dist.metadata.get("Name", "dependency")
    for file in dist.files or []:
        if any(part.lower().startswith(("license", "licence", "copying", "notice"))
               for part in file.parts) and Path(dist.locate_file(file)).is_file():
            target = dest / name / Path(file).name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(dist.locate_file(file), target)
for root in [Path(sys.base_prefix), Path(sys.base_prefix) / "tcl"]:
    if root.is_dir():
        for file in root.rglob("license.terms") if root.name == "tcl" else root.glob("LICENSE*"):
            if file.is_file():
                target = dest / "CPython-TclTk" / file.relative_to(root)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(file, target)
