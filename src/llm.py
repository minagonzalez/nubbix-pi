import os  # Lee el proveedor elegido y las claves desde el entorno.

from dotenv import load_dotenv  # Carga las variables del archivo .env.
from google import genai  # Cliente de Gemini.
from google.genai.errors import ServerError  # Error de servidor de Gemini.
from groq import APIStatusError, Groq  # Cliente de Groq.


def generar_con_groq(ticket, instrucciones, esquema):  # Envía el ticket a Groq.
    api_key = os.getenv("GROQ_API_KEY")  # Lee la clave que cargamos desde .env.
    if not api_key:
        raise SystemExit("Falta GROQ_API_KEY en el archivo .env")

    esquema = esquema.copy()  # Copia el diccionario antes de agregar la opción de Groq.
    esquema["additionalProperties"] = False  # El modo estricto de Groq exige prohibir campos extra.

    cliente = Groq(api_key=api_key)  # Prepara el cliente con la clave local.
    resultado = cliente.chat.completions.create(
        model="openai/gpt-oss-20b",  # Elige el modelo que ejecuta Groq.
        messages=[
            {"role": "system", "content": instrucciones},  # Prompt YAML y corrección si hubo un fallo.
            {"role": "user", "content": ticket},  # Texto del ticket.
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "triage_response",
                "strict": True,
                "schema": esquema,
            },
        },
    )

    uso = resultado.usage  # Lee los datos de consumo que informó Groq.
    return resultado.choices[0].message.content, {
        "provider": "groq",
        "input_tokens": uso.prompt_tokens if uso else None,
        "output_tokens": uso.completion_tokens if uso else None,
        "total_tokens": uso.total_tokens if uso else None,
    }

def generar_con_gemini(ticket, instrucciones, esquema):  # Envía el ticket a Gemini.
    api_key = os.getenv("GEMINI_API_KEY")  # Lee la clave sin mostrarla.

    if not api_key:  # Sale con un mensaje claro si falta la clave.
        raise SystemExit("Falta GEMINI_API_KEY en el archivo .env")

    client = genai.Client(api_key=api_key)  # Prepara la conexión a Gemini.
    resultado = client.models.generate_content(
        model="gemini-3.1-flash-lite",  # Usa el modelo que ya probaste.
        contents=ticket,  # Envía el texto que escribiste en la terminal.
        config={
            "system_instruction": instrucciones,  # Envía el prompt base y, si corresponde, la corrección.
            "response_mime_type": "application/json",  # Solicita JSON.
            "response_json_schema": esquema,  # Describe los campos esperados.
        },
    )

    uso = resultado.usage_metadata  # Lee los datos de consumo que informó Gemini.
    return resultado.text, {
        "provider": "gemini",
        "input_tokens": uso.prompt_token_count if uso else None,
        "output_tokens": uso.candidates_token_count if uso else None,
        "total_tokens": uso.total_token_count if uso else None,
    }


def generar_respuesta(ticket, instrucciones, esquema):  # Elige el principal y su respaldo.
    load_dotenv()  # Carga las claves y la configuración del archivo .env.
    proveedores = {"gemini": generar_con_gemini, "groq": generar_con_groq}
    principal = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
    if principal not in proveedores:
        raise SystemExit("LLM_PROVIDER debe ser gemini o groq.")

    otro_proveedor = "groq" if principal == "gemini" else "gemini"
    respaldo = os.getenv("LLM_FALLBACK_PROVIDER", otro_proveedor).strip().lower()
    if respaldo and (respaldo not in proveedores or respaldo == principal):
        raise SystemExit("LLM_FALLBACK_PROVIDER debe indicar el otro proveedor o quedar vacío.")

    try:
        return proveedores[principal](ticket, instrucciones, esquema)
    except (ServerError, APIStatusError) as error:
        # Gemini guarda el código en code y Groq en status_code.
        codigo = error.code if isinstance(error, ServerError) else error.status_code
        if codigo != 503 or not respaldo:
            raise  # Propaga el error original cuando no corresponde usar el respaldo.

    # Hace un único cambio de proveedor para esta llamada del router.
    return proveedores[respaldo](ticket, instrucciones, esquema)
