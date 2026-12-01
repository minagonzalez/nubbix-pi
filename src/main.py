import argparse  # Lee los argumentos que se pasan por la terminal.
from typing import Literal  # Permite especificar una lista de valores válidos.

from pathlib import Path  # Permite construir rutas a archivos.

import yaml  # Lee archivos YAML. Se instala con el nombre PyYAML.

from pydantic import BaseModel, Field, ValidationError  # Importa el error de validación.

from llm import generar_respuesta  # Importa el selector de proveedores.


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
    return prompt["system_instruction"]  # Devuelve el texto que va a recibir el proveedor.


parser = argparse.ArgumentParser(description="Clasifica un ticket de Nubbix")  # Prepara la CLI y su descripción de ayuda.
parser.add_argument("ticket", help="Texto del ticket de soporte")  # Define el texto del ticket como argumento obligatorio.
args = parser.parse_args()  # Lee los argumentos de la terminal y guarda el ticket en args.ticket.

instrucciones = cargar_prompt()  # Lee el prompt base del YAML.
esquema = TriageResponse.model_json_schema()  # Genera el esquema compartido por ambos proveedores.

try:
    texto_json = generar_respuesta(args.ticket, instrucciones, esquema)  # Primer intento.
    respuesta = TriageResponse.model_validate_json(texto_json or "")  # Valida el JSON.
except ValidationError as error:  # Captura errores de JSON o de los campos.
    detalle = error.errors(include_input=False, include_url=False, include_context=False)
    correccion = f"Corregí estos errores de validación y devolvé el JSON completo: {detalle}"

    try:
        texto_json = generar_respuesta(
            args.ticket,
            instrucciones + "\n\n" + correccion,  # Agrega al prompt el error que debe corregir.
            esquema,
        )  # Segundo intento.
        respuesta = TriageResponse.model_validate_json(texto_json or "")  # Valida de nuevo.
    except ValidationError:
        raise SystemExit("El proveedor no devolvió una respuesta válida tras dos intentos.")

print(respuesta.model_dump_json(indent=2))  # Imprime únicamente la respuesta validada.
