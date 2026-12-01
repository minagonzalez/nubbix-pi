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

## 12. Próximo paso del proyecto

Durante una prueba Gemini devolvió `503 UNAVAILABLE` por alta demanda. El próximo paso es agregar en `src/llm.py` un proveedor de respaldo configurable con `LLM_FALLBACK_PROVIDER`. La primera prueba será simular un `503` y comprobar que el mismo ticket pasa al respaldo una vez. El reintento de Pydantic sigue cubriendo respuestas cuyo JSON incumple el contrato.
