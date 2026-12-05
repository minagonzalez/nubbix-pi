# Bitácora del proyecto integrador de Nubbix

Estamos preparando el PI del Módulo 1. El objetivo del primer entregable es una CLI que reciba un ticket de soporte y devuelva JSON validado. La CLI ya funciona con Gemini y Groq y puede reintentar si la respuesta no cumple el contrato.

## 1. Crear la carpeta del proyecto

```bash
cd /Users/minagonzalez/Desktop/ai-engineering
mkdir -p M1/nubbix_pi
cd M1/nubbix_pi
pwd
```

`M1` quedó al mismo nivel que `M0`. Dentro de `M1`, `nubbix_pi` reúne los archivos del proyecto integrador. `mkdir -p` crea las carpetas necesarias y `pwd` muestra la ubicación actual. La ruta debe terminar en `/M1/nubbix_pi`.

## 2. Crear y activar el entorno virtual

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python --version
```

La primera línea crea `.venv` con Python 3.11. Ahí se instalan las librerías del proyecto. La segunda activa el entorno en esta terminal y suele agregar `(.venv)` al inicio de la línea. La tercera comprueba la versión de Python. Si abrís otra terminal, entrá a `M1/nubbix_pi` y volvé a ejecutar `source .venv/bin/activate`.

## 3. Instalar Pydantic

```bash
python -m pip install pydantic
python -m pip show pydantic
```

`python -m pip` usa el instalador asociado al Python activo. Comprobamos que Pydantic 2.14.4 quedó instalado dentro de `nubbix_pi/.venv`. Lo vamos a usar para exigir los cuatro campos de la respuesta (`answer`, `confidence`, `category`, `actions`) y validar valores como la categoría o el rango de confianza.

## 4. Probar la CLI con una respuesta simulada

Creamos `src/main.py` y usamos `argparse` para recibir el ticket en `args.ticket`. Primero usamos valores fijos para verificar el recorrido completo. Después los movimos a `generar_respuesta(ticket)` y comprobamos que el mismo ticket seguía devolviendo el mismo JSON.

```bash
python src/main.py "Me cobraron dos veces este mes"
```

Pydantic comprueba que `answer` sea texto, que `confidence` esté entre 0 y 1, que `category` sea `billing`, `technical`, `account` u `other`, y que `actions` sea una lista de textos. `model_dump_json(indent=2)` convierte la respuesta validada en JSON.

## 5. Configurar Git y guardar la clave de Gemini

Guardamos `GEMINI_API_KEY` en el archivo local `.env`. En `.gitignore` agregamos `.env` y `.venv/` y verificamos que Git los ignore.

```bash
git check-ignore .env .venv/
```

Inicializamos Git con la rama `main` y vinculamos el repositorio privado de Nubbix como `origin`. El primer commit (`6b0fa71`) incluyó la CLI simulada, la bitácora y el archivo `.gitignore`.

## 6. Probar Gemini y conectarlo a la CLI

```bash
python -m pip install google-genai python-dotenv
python probar_gemini.py
```

El script de prueba usa `load_dotenv()` y `os.getenv("GEMINI_API_KEY")` para cargar la clave. Envía un ticket ficticio a `gemini-3.1-flash-lite` y muestra la respuesta de texto.

Después conectamos Gemini a `generar_respuesta()`. La CLI envía el esquema generado por `TriageResponse.model_json_schema()` y valida el texto devuelto con `TriageResponse.model_validate_json()`. Probamos un cobro duplicado y un error 500 para comprobar que la categoría cambia según el ticket.

## 7. Cargar las instrucciones desde YAML

```bash
python -m pip install PyYAML
```

Movimos las instrucciones a `prompts/triage_v1.yaml`. La función `cargar_prompt()` ubica el archivo a partir de `src/main.py`, lo lee con `yaml.safe_load()` y devuelve `system_instruction`. Así podemos editar y versionar el prompt desde su propio archivo.

## 8. Probar el reintento ante una respuesta inválida

Cuando Pydantic lanza `ValidationError`, la CLI envía a Gemini el detalle de qué debe corregir y valida el segundo intento. Si vuelve a fallar, termina con un mensaje claro.

Para comprobarlo, sustituimos temporalmente la primera llamada por `texto_json = "{}"`. Ese objeto es JSON válido, pero carece de los cuatro campos obligatorios. Pydantic lo rechazó y la llamada del segundo intento devolvió una respuesta válida. Después restauramos `texto_json = generar_respuesta(args.ticket)`.

El commit `c8f6a64` reúne la integración con Gemini, el prompt YAML y el reintento. Lo subimos a `origin/main` con `git push origin main`.

## 9. Probar Groq y seleccionar el proveedor

Instalamos el SDK con `python -m pip install groq`, guardamos `GROQ_API_KEY` en el `.env` local y ejecutamos `python probar_groq.py`. El script hizo una llamada de prueba con `openai/gpt-oss-20b`, un modelo creado por OpenAI que en este caso ejecuta Groq.

Agregamos `LLM_PROVIDER=gemini` al `.env` para elegir el proveedor principal. La CLI también usa Gemini si falta esa variable. Podemos cambiar a Groq para una sola ejecución desde la terminal.

```bash
LLM_PROVIDER=gemini python src/main.py "Me cobraron dos veces este mes"
LLM_PROVIDER=groq python src/main.py "Me cobraron dos veces este mes"
```

## 10. Separar la CLI de las llamadas a los modelos

`src/main.py` recibe el ticket, lee el prompt YAML, genera el esquema Pydantic, valida el JSON y hace un reintento si la validación falla. `src/llm.py` lee la configuración y llama al proveedor elegido. Ambas integraciones usan el mismo prompt y esquema. Groq usa una copia del esquema para agregar la restricción de campos extra que exige su modo estricto.

Probamos con respuestas simuladas la selección de ambos proveedores y el reintento cuando el primero devuelve `{}`. Después ejecutamos la CLI con ambos proveedores reales.

## 11. Registrar el primer ticket con dos pedidos

Con «Quiero saber por que el servicio funciona tan lento y a donde me llega la factura?», Gemini devolvió `other` y Groq devolvió `technical`. El ticket combina un problema técnico y una consulta de facturación. Queda para la etapa de prompts y evals definir cómo elegir una categoría cuando hay dos pedidos y agregar casos similares al dataset.

El modelo genera `confidence` y Pydantic comprueba que esté entre 0 y 1. Las evals pueden servir para revisar si los tickets con confianza alta tienen menos errores de clasificación.

## 12. Agregar respaldo ante errores 503

Gemini devolvió `503 UNAVAILABLE` por alta demanda durante una prueba. Agregamos un respaldo en `src/llm.py` para enviar el mismo ticket al otro proveedor cuando el principal devuelve 503. Por defecto, Gemini respalda a Groq y Groq respalda a Gemini. `LLM_FALLBACK_PROVIDER` permite indicar el respaldo o desactivarlo con un valor vacío.

Simulamos el 503 en ambas direcciones y verificamos que el router llama al respaldo una vez. El reintento de `main.py` sigue cubriendo errores de validación del JSON. Subimos la integración de Groq y el respaldo en el commit `bb98e57`.

## 13. Crear la segunda versión del prompt

Creamos `prompts/triage_v2.yaml` con las instrucciones de v1 y cuatro ejemplos de clasificación, uno por categoría. Esta técnica se llama *few-shot*. Los ejemplos del prompt son distintos de los casos de evaluación.

Agregamos `--prompt v1` y `--prompt v2` a la CLI. La v1 quedó como opción predeterminada. Durante el cambio faltó declarar el argumento obligatorio `ticket` en `argparse`. Lo agregamos nuevamente y verificamos que ambas versiones recibieran el ticket y cargaran su YAML.

## 14. Crear el dataset y ejecutar la primera evaluación

Armamos `evals/dataset.jsonl` con ocho tickets ficticios, dos por categoría. Cada línea guarda el texto en `ticket` y la etiqueta de referencia en `expected_category`. El modelo recibe solo el ticket y el runner usa la etiqueta para calcular los aciertos.

```bash
python evals/runner.py
```

El runner ejecutó la CLI 16 veces, ocho por versión, con el mismo modelo de Groq y el respaldo desactivado. Según la primera corrida, v1 y v2 lograron **8/8** cada una, con **2/2** en cada categoría. El empate es un resultado preliminar sobre los ocho casos iniciales.

## 15. Comparar los prompts con 30 tickets

Sumamos 22 tickets y les asignamos una categoría esperada antes de evaluar. Varios mencionan términos de otra categoría, por ejemplo una factura que la app no logra descargar. La etiqueta se decide según el pedido principal.

Volvimos a correr `python evals/runner.py` con Groq y el respaldo desactivado.

| Versión | Total | billing | technical | account | other |
| --- | --- | --- | --- | --- | --- |
| v1 | 27/30 (90 %) | 8/8 | 8/8 | 6/7 | 5/7 |
| v2 | 30/30 (100 %) | 8/8 | 8/8 | 7/7 | 7/7 |

La v2 acertó tres casos más en esta corrida, uno de `account` y dos de `other`. Es la evidencia que tenemos para preferir los ejemplos *few-shot* en este dataset.

## 16. Registrar latencia y tokens por intento

En `src/main.py`, `perf_counter()` mide los segundos desde la primera llamada hasta que Pydantic valida la respuesta. El tiempo incluye el reintento o el respaldo si se usaron. `src/llm.py` devuelve el texto JSON junto con el proveedor y los tokens que reporta la API.

Guardamos cada consumo en `usos` antes de validar el JSON. Así, una respuesta inválida puede aportar tokens al total. `src/metrics.py` escribe una línea en `data/metrics.jsonl` por ticket resuelto, con fecha UTC, versión del prompt, latencia, proveedor de la respuesta validada, detalle en `attempts` y totales de tokens. Si falta un dato de uso en una respuesta registrada, su total queda en `null`. Una llamada que falla con 503 sin devolver datos de uso aporta tiempo a la latencia.

Con Groq verificamos una línea con un intento, 407 tokens de entrada, 274 de salida y 681 en total, en 1,486 segundos. Subimos el dataset, el runner, el prompt v2 y las métricas en el commit `2755a15`.

## 17. Verificar el consumo de dos intentos

Usamos respuestas simuladas con `unittest.mock`. La primera devolvió `{}` con 150 tokens y Pydantic la rechazó. La segunda devolvió un JSON válido con 180 tokens. Verificamos una única línea de métricas con dos entradas en `attempts` y 330 tokens en total (220 de entrada y 110 de salida). La prueba escribió en una carpeta temporal y funcionó sin llamar a las APIs.

## 18. Estimar el costo por modelo

En `src/llm.py`, el mismo nombre de modelo se usa para hacer la llamada y llenar el campo `model`. Gemini también registra `reasoning_tokens` porque los tokens de razonamiento se estiman con la tarifa de salida.

En `src/metrics.py`, multiplicamos los tokens de entrada y de salida facturables por sus tarifas respectivas y dividimos por un millón. Guardamos `estimated_cost_usd` para cada intento y sumamos los importes para el ticket. Si falta la tarifa o un dato de consumo necesario, el costo de ese intento y el total quedan en `null`.

Las tarifas de referencia en el código son USD 0,17 de entrada y 0,36 de salida para `openai/gpt-oss-20b`, y USD 0,25 y 1,50 para `gemini-3.1-flash-lite`, siempre por millón de tokens. Son estimaciones a tarifa estándar. La ficha individual de Groq lista valores distintos de los del catálogo que usamos. [Catálogo de Groq](https://console.groq.com/docs/models) · [Ficha de GPT-OSS 20B](https://console.groq.com/docs/model/openai/gpt-oss-20b) · [Precios de Gemini](https://ai.google.dev/gemini-api/docs/pricing#gemini-3.1-flash-lite)

Probamos un consumo simulado de cada proveedor. Los costos calculados fueron USD 0,00016783 para Groq y USD 0,000115 para Gemini, con un total de USD 0,00028283. También comprobamos que un dato de consumo faltante produce un total en `null`.

## 19. Registrar el fallback en una llamada real

La prueba directa a Gemini devolvió `503 UNAVAILABLE` por alta demanda. Con `LLM_PROVIDER=gemini` y `LLM_FALLBACK_PROVIDER=groq`, Groq pudo responder al mismo ticket. Agregamos en `llm.py` el proveedor solicitado y la información del respaldo. `metrics.py` los incluye en el registro general y conserva el detalle en `attempts`.

La línea final mostró `requested_provider: "gemini"`, `provider: "groq"`, `fallback_used: true` y `fallback_reason: "http_503"`. La latencia fue de 2,52 segundos e incluyó ambas llamadas. Groq reportó 410 tokens de entrada y 402 de salida, 812 en total, con un costo estimado de USD 0,00021442. Gemini no devolvió datos de consumo y por eso el detalle de `attempts` contiene solo la respuesta de Groq.

## 20. Agregar guardrails de entrada y salida

`src/guardrails.py` revisa el ticket antes de enviarlo al modelo y busca pedidos de credenciales en `answer` y `actions` después de que Pydantic valida el JSON. Probamos un reclamo normal y un pedido de mostrar el prompt interno. El primero se clasificó como `billing` y el segundo se bloqueó antes de llamar al proveedor.

Probamos el control de salida primero como función y después desde la CLI con una respuesta simulada. El JSON tenía la estructura correcta, pero incluía «Compartí tu contraseña» como acción. Verificamos que la CLI mostrara el motivo del bloqueo, dejara vacía la salida estándar y no registrara el ticket como resuelto. Los controles se basan en frases concretas.

## 21. Medir la latencia de cada proveedor

Conservamos `latency_seconds` como duración total de la solicitud y agregamos `provider_calls` para registrar proveedor, modelo, duración, estado y código HTTP por llamada. Con un 503 simulado, vimos una llamada fallida a Gemini y una exitosa a Groq. También simulamos un JSON inválido y verificamos que el reintento quedara registrado como una segunda llamada al mismo proveedor.

`attempts` sigue guardando el consumo de las respuestas recibidas. Por eso una llamada fallida puede aparecer en `provider_calls` y carecer de datos de tokens y costo en `attempts`.

## 22. Preparar la configuración y el README

Creamos `.env.example` con claves vacías y respaldo desactivado en la plantilla. Fijamos en `requirements.txt` las cinco dependencias verificadas en el entorno de desarrollo. El `README.md` explica cómo instalar la CLI, elegir proveedor y prompt, reproducir las evaluaciones, interpretar las métricas y entender el alcance de los guardrails. También documenta el uso de IA como apoyo durante el desarrollo.

Subimos estos avances a `main` en el commit `b796a59`.

## Próximos pasos

Verificar la instalación y el uso desde un clon limpio, completar un extra credit de la rúbrica y revisar el repositorio antes de hacerlo público para la entrega.
