import argparse
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path


parser = argparse.ArgumentParser(description="Evalúa la clasificación de tickets de Nubbix")
parser.add_argument("--comparar-modelos", action="store_true", help="Compara Groq y Gemini con el prompt v2.")
args = parser.parse_args()

raiz = Path(__file__).resolve().parent.parent
archivo = raiz / "evals" / "dataset.jsonl"
casos = [json.loads(linea) for linea in archivo.read_text(encoding="utf-8").splitlines() if linea.strip()]
totales = Counter(caso["expected_category"] for caso in casos)

# La ejecución habitual compara prompts. El modo extra mantiene fijo el prompt.
corridas = [("groq", "v2"), ("gemini", "v2")] if args.comparar_modelos else [("groq", "v1"), ("groq", "v2")]
entorno = os.environ.copy()
entorno["LLM_FALLBACK_PROVIDER"] = ""  # Cada resultado debe venir del proveedor evaluado.

for proveedor, version in corridas:
    entorno["LLM_PROVIDER"] = proveedor
    aciertos = Counter()
    respondidos = Counter()
    fallos = Counter()
    print(f"\nEvaluando {proveedor} con {version} ({len(casos)} tickets)...", flush=True)

    for numero, caso in enumerate(casos, start=1):
        esperada = caso["expected_category"]
        try:
            resultado = subprocess.run(
                [sys.executable, "src/main.py", "--prompt", version, "--", caso["ticket"]],
                cwd=raiz,
                env=entorno,
                capture_output=True,
                text=True,
                timeout=30,  # Evita que una llamada detenida frene toda la evaluación.
            )
        except subprocess.TimeoutExpired:
            fallos["timeout"] += 1
            print(f"  Caso {numero}: tiempo de espera agotado.", flush=True)
            continue

        if resultado.returncode != 0:
            motivo = "HTTP 503" if "503 UNAVAILABLE" in resultado.stderr or "Error code: 503" in resultado.stderr else "error de CLI/API"
            fallos[motivo] += 1
            print(f"  Caso {numero}: {motivo}.", flush=True)
            continue

        obtenida = json.loads(resultado.stdout)["category"]
        respondidos[esperada] += 1
        if obtenida == esperada:
            aciertos[esperada] += 1
        else:
            print(f"  Caso {numero}: esperada {esperada}, obtenida {obtenida}.", flush=True)

    print(f"{proveedor} | {version} | Aciertos totales: {sum(aciertos.values())}/{len(casos)}")
    print(f"  Respuestas válidas: {sum(respondidos.values())}/{len(casos)}")
    for categoria, total in totales.items():
        print(f"  {categoria}: {aciertos[categoria]}/{total} ({respondidos[categoria]} respondidos)")
    print(f"  Fallos sin respuesta válida: {sum(fallos.values())} {dict(fallos)}", flush=True)
