import json  # Convierte el diccionario de métricas en texto JSON.
from datetime import datetime, timezone  # Permite obtener la fecha y hora en UTC.
from pathlib import Path  # Permite construir la ruta al archivo.


def registrar_metrica(version_prompt, latencia, usos):  # Recibe la versión y el tiempo medido en main.py.
    metrica = {
        "timestamp": datetime.now(timezone.utc).isoformat(),  # Fecha y hora en UTC.
        "prompt_version": version_prompt,  # Guarda "v1" o "v2".
        "latency_seconds": round(latencia, 3),  # Guarda los segundos con hasta tres decimales.
    }

    metrica["provider"] = usos[-1]["provider"]  # Proveedor de la respuesta validada.
    metrica["attempts"] = usos  # Consumo reportado por cada intento.

    for campo in ("input_tokens", "output_tokens", "total_tokens"):
        valores = [uso[campo] for uso in usos]
        # El total queda en null si algún intento no informó este dato.
        metrica[campo] = sum(valores) if all(valor is not None for valor in valores) else None

    raiz = Path(__file__).resolve().parent.parent  # Desde src/metrics.py sube a nubbix_pi.
    ruta = raiz / "data" / "metrics.jsonl"  # Ubica el archivo de métricas.
    ruta.parent.mkdir(parents=True, exist_ok=True)  # Crea data/ si hace falta.

    with ruta.open("a", encoding="utf-8") as archivo:  # "a" agrega al final.
        archivo.write(json.dumps(metrica) + "\n")  # Escribe un objeto JSON por línea.