# Nubbix

CLI de triage para tickets de soporte ficticios. Recibe el texto de un ticket, lo clasifica y genera una respuesta breve con acciones sugeridas para un agente humano.

## Instalación

Requiere Python 3.11 y una clave de API del proveedor que vayas a usar. Los comandos de activación son para macOS o Linux.

```bash
git clone https://github.com/minagonzalez/nubbix-pi.git
cd nubbix-pi
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp -n .env.example .env
```

Completá en `.env` la clave correspondiente. Git ignora ese archivo.

| Variable | Uso |
| --- | --- |
| `GEMINI_API_KEY` | Clave para Gemini con `gemini-3.1-flash-lite`. |
| `GROQ_API_KEY` | Clave para Groq con `openai/gpt-oss-20b`. El runner de evaluación usa Groq. |
| `GEMINI_MODEL` | Modelo de Gemini. Predeterminado: `gemini-3.1-flash-lite`. |
| `GROQ_MODEL` | Modelo de Groq. Predeterminado: `openai/gpt-oss-20b`. |
| `LLM_PROVIDER` | Proveedor principal. Acepta `gemini` o `groq`. Si se omite, usa Groq. |
| `LLM_FALLBACK_PROVIDER` | El otro proveedor para fallos HTTP 503. El valor vacío desactiva el respaldo, como en la plantilla. Si la variable se omite, se elige el otro proveedor. Para usar el respaldo, configurá ambas claves. |

Si cambiás un modelo, elegí uno que admita salidas JSON con esquema. Agregá su tarifa en `src/metrics.py` para obtener una estimación de costo.

## Uso de la CLI

Los siguientes comandos desactivan el respaldo para probar cada proveedor por separado. `--prompt v2` elige la versión con ejemplos. Si omitís `--prompt`, la CLI usa v1.

```bash
LLM_PROVIDER=groq LLM_FALLBACK_PROVIDER= python src/main.py --prompt v2 "Me cobraron dos veces este mes"
tail -n 1 data/metrics.jsonl | python -m json.tool
```

Para verificar la instalación, empezá con Groq. Comprobá que la CLI devuelva los cuatro campos del contrato y que la última línea de métricas tenga un timestamp nuevo y `provider: "groq"`. Después podés correr `python evals/runner.py` para repetir la evaluación de prompts.

Si querés probar Gemini por separado, completá su clave y ejecutá:

```bash
LLM_PROVIDER=gemini LLM_FALLBACK_PROVIDER= python src/main.py --prompt v2 "El panel de reportes me muestra error 500"
```

Ejemplo de salida para el primer ticket. El texto y la confianza pueden variar entre llamadas.

```json
{
  "answer": "Vamos a revisar si se duplicó el cargo de tu suscripción.",
  "confidence": 0.9,
  "category": "billing",
  "actions": ["Verificar los movimientos de la suscripción"]
}
```

Pydantic valida los cuatro campos. Las categorías posibles son `billing`, `technical`, `account` y `other`. El modelo propone `confidence` y el esquema exige un valor entre 0 y 1.

## Prompts y evaluación

La [v1](prompts/triage_v1.yaml) contiene las instrucciones base (*zero-shot*). La [v2](prompts/triage_v2.yaml) agrega cuatro ejemplos de clasificación (*few-shot*), uno por categoría. Los ejemplos del prompt son distintos de los tickets de evaluación.

```bash
python evals/runner.py
```

El runner usa el mismo modelo de Groq para ambas versiones, con el respaldo desactivado. Los resultados de referencia corresponden a `openai/gpt-oss-20b`. Envía el texto de cada ticket y compara la categoría devuelta con la etiqueta esperada en [dataset.jsonl](evals/dataset.jsonl). Resultados de la corrida de referencia con 30 tickets.

| Prompt | Global | billing | technical | account | other |
| --- | ---: | ---: | ---: | ---: | ---: |
| v1 | 27/30 (90 %) | 8/8 | 8/8 | 6/7 | 5/7 |
| v2 | 30/30 (100 %) | 8/8 | 8/8 | 7/7 | 7/7 |

Para este dataset, v2 fue la mejor opción. Acertó tres casos más, uno en `account` y dos en `other`. El runner mide aciertos de clasificación.

## Extra credit: comparación de modelos

```bash
GEMINI_MODEL=gemini-3.1-flash-lite GROQ_MODEL=openai/gpt-oss-20b python evals/runner.py --comparar-modelos
```

Esta corrida usa las dos claves configuradas en `.env`, el prompt v2 y los mismos 30 tickets para ambos modelos, con el respaldo desactivado. El runner separa las clasificaciones incorrectas de los casos que quedaron sin respuesta válida.

| Proveedor y modelo | Aciertos sobre 30 | Aciertos entre respuestas válidas | Sin respuesta válida |
| --- | ---: | ---: | ---: |
| Groq · `openai/gpt-oss-20b` | 27/30 | 27/30 | 0 |
| Gemini · `gemini-3.1-flash-lite` | 26/30 | 26/26 | 4 |

Gemini acertó todos los casos que logró responder. Quedaron tres errores de CLI/API sin causa específica en el reporte y un tiempo de espera agotado. Groq respondió los 30 tickets y clasificó mal tres. En esta corrida, Groq resolvió correctamente un ticket más del conjunto completo. Su 27/30 corresponde a esta ejecución y el 30/30 de v2 en la tabla anterior corresponde a la corrida de comparación de prompts.


## Verificación desde un clon limpio

Volvimos a instalar el proyecto en una carpeta nueva y corrimos las dos evaluaciones. Estos resultados corresponden a una ejecución distinta de las corridas de referencia anteriores.

| Prueba | Aciertos sobre 30 | Respuestas válidas |
| --- | ---: | ---: |
| Comparación de prompts · Groq v1 | 26/30 | 30/30 |
| Comparación de prompts · Groq v2 | 29/30 | 30/30 |
| Comparación de modelos · Groq v2 | 29/30 | 30/30 |
| Comparación de modelos · Gemini v2 | 27/30 | 27/30 |

Gemini acertó los 27 tickets que respondió. Los tres restantes quedaron registrados como `error de CLI/API`, sin un código específico. Groq entregó una respuesta válida para los 30 tickets en ambas evaluaciones, lo que respalda su elección como proveedor principal.

## Reintentos y controles de seguridad

- Si Pydantic rechaza el JSON, la CLI vuelve a pedir una respuesta una vez con el detalle del error.
- Si el proveedor principal devuelve HTTP 503 y hay un respaldo configurado, el router envía el mismo ticket al respaldo.
- El control de entrada revisa tickets vacíos y frases conocidas que intentan modificar las instrucciones o pedir el prompt interno.
- El control de salida revisa `answer` y `actions` para detectar frases que piden credenciales. Una prueba simuló una acción que pedía la contraseña y comprobó que la CLI terminaba sin imprimir el JSON. Los filtros se basan en frases y su cobertura depende de la formulación.

## Métricas

Cada ticket resuelto agrega una línea a [data/metrics.jsonl](data/metrics.jsonl) con fecha UTC, versión del prompt, proveedor solicitado y efectivo, y datos del respaldo cuando se usa.

- `latency_seconds` mide desde la primera llamada hasta que se valida la respuesta y pasa el control de salida.
- `provider_calls` registra proveedor, modelo, duración y resultado de cada llamada, incluidos errores como HTTP 503.
- `attempts` detalla el uso y el costo de las respuestas recibidas. Los totales incluyen el consumo reportado por respuestas que requirieron un reintento.

El costo estimado suma, para cada intento, los tokens de entrada y salida multiplicados por sus tarifas respectivas y divididos por un millón. Para Gemini, se agregan los tokens de razonamiento a la salida facturable. Las tarifas de referencia están en [metrics.py](src/metrics.py). El total queda en `null` si falta una tarifa o un dato necesario. El cobro real depende del plan y de los descuentos aplicables.

```bash
tail -n 1 data/metrics.jsonl | python -m json.tool
```