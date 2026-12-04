import json  # Convierte el diccionario de métricas en texto JSON.
from datetime import datetime, timezone  # Permite obtener la fecha y hora en UTC.
from pathlib import Path  # Permite construir la ruta al archivo.

# USD por millón de tokens: (entrada, salida).
TARIFAS = {
    ("groq", "openai/gpt-oss-20b"): (0.17, 0.36),
    ("gemini", "gemini-3.1-flash-lite"): (0.25, 1.50),
}


def calcular_costo(uso):
    tarifa = TARIFAS.get((uso["provider"], uso.get("model")))
    entrada = uso.get("input_tokens")
    salida = uso.get("output_tokens")

    if tarifa is None or entrada is None or salida is None:
        return None  # Sin tarifa o sin datos de uso, el costo queda desconocido.

    salida += uso.get("reasoning_tokens") or 0  # Suma el razonamiento informado aparte.
    precio_entrada, precio_salida = tarifa
    return (entrada * precio_entrada + salida * precio_salida) / 1_000_000

def registrar_metrica(version_prompt, latencia, usos, llamadas):  # Recibe la versión y el tiempo medido en main.py.
    metrica = {
        "timestamp": datetime.now(timezone.utc).isoformat(),  # Fecha y hora en UTC.
        "prompt_version": version_prompt,  # Guarda "v1" o "v2".
        "latency_seconds": round(latencia, 3),  # Guarda los segundos con hasta tres decimales.
    }

    metrica["provider_calls"] = llamadas  # Incluye las llamadas fallidas y las exitosas.
    metrica["provider"] = usos[-1]["provider"]  # Proveedor de la respuesta validada.
    metrica["requested_provider"] = usos[0]["requested_provider"]
    metrica["fallback_used"] = any(uso["fallback_used"] for uso in usos)
    if metrica["fallback_used"]:
        metrica["fallback_reason"] = "http_503"
    costos = [calcular_costo(uso) for uso in usos]
    metrica["attempts"] = [
        {**uso, "estimated_cost_usd": round(costo, 9) if costo is not None else None}
        for uso, costo in zip(usos, costos)
    ]
    metrica["estimated_cost_usd"] = (
        round(sum(costos), 9) if all(costo is not None for costo in costos) else None
    )

    for campo in ("input_tokens", "output_tokens", "total_tokens"):
        valores = [uso[campo] for uso in usos]
        # El total queda en null si algún intento no informó este dato.
        metrica[campo] = sum(valores) if all(valor is not None for valor in valores) else None

    raiz = Path(__file__).resolve().parent.parent  # Desde src/metrics.py sube a nubbix_pi.
    ruta = raiz / "data" / "metrics.jsonl"  # Ubica el archivo de métricas.
    ruta.parent.mkdir(parents=True, exist_ok=True)  # Crea data/ si hace falta.

    with ruta.open("a", encoding="utf-8") as archivo:  # "a" agrega al final.
        archivo.write(json.dumps(metrica) + "\n")  # Escribe un objeto JSON por línea.
