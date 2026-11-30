import os  # Permite leer la clave desde una variable de entorno.

from dotenv import load_dotenv  # Carga las variables del archivo .env.
from google import genai  # Importa el cliente de Gemini.

import argparse  # Lee los argumentos que se pasan por la terminal.
from typing import Literal  # Permite especificar una lista de valores válidos.

from pathlib import Path  # Permite construir rutas a archivos.

import yaml  # Lee archivos YAML. Se instala con el nombre PyYAML.

from pydantic import BaseModel, Field, ValidationError  # Importa el error de validación.


class TriageResponse(BaseModel):  # Define la estructura de la respuesta que Pydantic valida.
    answer: str  # La respuesta al cliente es un texto.
    confidence: float = Field(ge=0, le=1)  # La confianza es un número entre 0 y 1 inclusive.
    category: Literal["billing", "technical", "account", "other"]  # Solo acepta estas cuatro categorías.
    actions: list[str]  # Las acciones sugeridas son una lista de textos.


def cargar_prompt():
    raiz = Path(__file__).resolve().parent.parent  # Desde src/main.py sube a nubbix_pi.
    ruta = raiz / "prompts" / "triage_v1.yaml"  # Arma la ruta al archivo del prompt.
    texto = ruta.read_text(encoding="utf-8")  # Lee el archivo respetando los acentos.
    prompt = yaml.safe_load(texto)  # Convierte el YAML en un diccionario.
    return prompt["system_instruction"]  # Devuelve el texto que va a recibir Gemini.


def generar_respuesta(ticket, correccion=""):  # La primera llamada usa una corrección vacía.
    instrucciones = cargar_prompt()  # Lee el prompt base de triage_v1.yaml.
    if correccion:  # Agrega una indicación extra para el segundo intento.
        instrucciones += "\n\n" + correccion
    load_dotenv()  # Carga el archivo .env.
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
            "response_json_schema": TriageResponse.model_json_schema(),  # Describe los campos esperados.
        },
    )

    return resultado.text  # Devuelve el JSON que Gemini mandó como texto.


parser = argparse.ArgumentParser(description="Clasifica un ticket de Nubbix")  # Prepara la CLI y su descripción de ayuda.
parser.add_argument("ticket", help="Texto del ticket de soporte")  # Define el texto del ticket como argumento obligatorio.
args = parser.parse_args()  # Lee los argumentos de la terminal y guarda el ticket en args.ticket.

try:
    texto_json = generar_respuesta(args.ticket)  # Primer intento.
    respuesta = TriageResponse.model_validate_json(texto_json or "")  # Valida el JSON.
except ValidationError as error:  # Captura errores de JSON o de los campos.
    detalle = error.errors(include_input=False, include_url=False, include_context=False)
    correccion = f"Corregí estos errores de validación y devolvé el JSON completo: {detalle}"

    try:
        texto_json = generar_respuesta(args.ticket, correccion)  # Segundo intento.
        respuesta = TriageResponse.model_validate_json(texto_json or "")  # Valida de nuevo.
    except ValidationError:
        raise SystemExit("Gemini no devolvió una respuesta válida tras dos intentos.")

print(respuesta.model_dump_json(indent=2))  # Imprime únicamente la respuesta validada.
