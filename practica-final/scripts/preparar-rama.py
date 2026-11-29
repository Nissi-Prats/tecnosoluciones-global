"""Copia esta versión a una rama de entrega sin sustituir el código previo del equipo."""
from pathlib import Path
import shutil
import subprocess
import sys

origen=Path(__file__).resolve().parents[1]
if len(sys.argv)!=2:
    sys.exit("Uso: python3 scripts/preparar-rama.py RUTA_AL_CLON")
repo=Path(sys.argv[1]).resolve()
if not (repo/".git").exists():
    sys.exit("Selecciona la carpeta del clon de Git.")
rama=subprocess.check_output(["git","-C",str(repo),"branch","--show-current"],text=True).strip()
if rama!="entrega-enrique":
    sys.exit("Ejecuta en el clon: git switch -c entrega-enrique")
destino=repo/"practica-final"
flujo=repo/".github"/"workflows"/"practica-enrique.yml"
if destino.exists() or flujo.exists():
    sys.exit("La carpeta o el flujo de esta entrega ya existe. Revisa los archivos que ya se prepararon.")
destino.mkdir()
for nombre in ["app","db","infra","scripts","tests"]:
    shutil.copytree(origen/nombre,destino/nombre,ignore=shutil.ignore_patterns("__pycache__","*.pyc"))
for nombre in ["Dockerfile","requirements.txt","README.md",".dockerignore",".gitignore"]:
    shutil.copy2(origen/nombre,destino/nombre)
plantilla=(origen/".github"/"workflows"/"practica.yml").read_text()
plantilla=plantilla.replace("on: [push, workflow_dispatch]","on:\n  push:\n    branches: [entrega-enrique]\n  workflow_dispatch:")
plantilla=plantilla.replace("permissions:","defaults:\n  run:\n    working-directory: practica-final\npermissions:",1)
flujo.parent.mkdir(parents=True,exist_ok=True)
flujo.write_text(plantilla)
print("Versión lista en practica-final. El código original permanece en la raíz del repositorio.")
