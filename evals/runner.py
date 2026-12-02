import json
import os
import subprocess
import sys
from pathlib import Path

raiz = Path(__file__).resolve().parent.parent  # Carpeta nubbix_pi.
archivo = raiz / "evals" / "dataset.jsonl"
casos = [
    json.loads(linea)  # Convierte cada línea de JSONL en un diccionario.
    for linea in archivo.read_text(encoding="utf-8").splitlines()
    if linea.strip()
]

entorno = os.environ.copy()  # Conserva las variables de la terminal.
entorno["LLM_PROVIDER"] = "groq"  # Usa el mismo proveedor en ambas corridas.
entorno["LLM_FALLBACK_PROVIDER"] = ""  # Desactiva el respaldo durante la comparación.

for version in ("v1", "v2"):
    totales = {}
    aciertos = {}

    for caso in casos:
        esperada = caso["expected_category"]  # El runner usa esta etiqueta para corregir.
        totales[esperada] = totales.get(esperada, 0) + 1

        resultado = subprocess.run(
            [sys.executable, "src/main.py", "--prompt", version, caso["ticket"]],
            cwd=raiz,
            env=entorno,
            capture_output=True,
            text=True,
        )  # Ejecuta la CLI con el mismo Python que ejecuta el runner.

        if resultado.returncode != 0:
            raise SystemExit(f"Falló la CLI con {version}:\n{resultado.stderr.strip()}")

        obtenida = json.loads(resultado.stdout)["category"]  # Lee la categoría del JSON.
        if obtenida == esperada:
            aciertos[esperada] = aciertos.get(esperada, 0) + 1
        else:
            print(f"{version} | {caso['ticket']} | Esperada: {esperada}, obtenida: {obtenida}")

    print(f"\n{version} | Aciertos totales: {sum(aciertos.values())}/{len(casos)}")
    for categoria, total in totales.items():
        print(f"  {categoria}: {aciertos.get(categoria, 0)}/{total}")