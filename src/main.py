import argparse  # Lee los argumentos que se pasan por la terminal.
from time import perf_counter  # Mide el tiempo transcurrido en segundos.
from typing import Literal  # Permite especificar una lista de valores válidos.

from pathlib import Path  # Permite construir rutas a archivos.

import yaml  # Lee archivos YAML. Se instala con el nombre PyYAML.

from pydantic import BaseModel, Field, ValidationError  # Importa el error de validación.

from llm import generar_respuesta  # Importa el selector de proveedores.
from metrics import registrar_metrica  # Importa la función que guarda las métricas.
from guardrails import revisar_entrada, revisar_salida


class TriageResponse(BaseModel):  # Define la estructura de la respuesta que Pydantic valida.
    answer: str  # La respuesta al cliente es un texto.
    confidence: float = Field(ge=0, le=1)  # La confianza es un número entre 0 y 1 inclusive.
    category: Literal["billing", "technical", "account", "other"]  # Solo acepta estas cuatro categorías.
    actions: list[str]  # Las acciones sugeridas son una lista de textos.


def cargar_prompt(version):  # Recibe "v1" o "v2" desde la terminal.
    raiz = Path(__file__).resolve().parent.parent  # Desde src/main.py sube a nubbix_pi.
    ruta = raiz / "prompts" / f"triage_{version}.yaml"  # Elige el archivo según la versión.
    texto = ruta.read_text(encoding="utf-8")  # Lee el archivo respetando los acentos.
    prompt = yaml.safe_load(texto)  # Convierte el YAML en un diccionario.
    return prompt["system_instruction"]  # Devuelve el texto que va a recibir el proveedor.


parser = argparse.ArgumentParser(description="Clasifica un ticket de Nubbix")  # Prepara la CLI y su descripción de ayuda.
parser.add_argument("ticket", help="Texto del ticket de soporte")  # Recibe el ticket como argumento obligatorio.
parser.add_argument(
    "--prompt",
    choices=["v1", "v2"],  # argparse solo acepta estas dos versiones.
    default="v1",  # Usa v1 si omitís la opción.
    help="Versión del prompt de clasificación",
)
args = parser.parse_args()  # Lee los argumentos de la terminal y guarda el ticket en args.ticket.
motivo = revisar_entrada(args.ticket)
if motivo:
    raise SystemExit(motivo)  # Termina antes de llamar al proveedor.

instrucciones = cargar_prompt(args.prompt)  # Carga el YAML elegido.
esquema = TriageResponse.model_json_schema()  # Genera el esquema compartido por ambos proveedores.


usos = []  # Guarda el consumo reportado por cada intento.
llamadas = []  # Reúne los tiempos del proveedor principal y del respaldo.
inicio = perf_counter()  # Empieza a medir justo antes de la primera llamada.
try:
    texto_json, uso = generar_respuesta(args.ticket, instrucciones, esquema, llamadas)  # Primer intento.
    usos.append(uso)  # Guarda el consumo del primer intento.
    respuesta = TriageResponse.model_validate_json(texto_json or "")  # Valida el JSON.
except ValidationError as error:  # Captura errores de JSON o de los campos.
    detalle = error.errors(include_input=False, include_url=False, include_context=False)
    correccion = f"Corregí estos errores de validación y devolvé el JSON completo: {detalle}"

    try:
        texto_json, uso = generar_respuesta(
            args.ticket,
            instrucciones + "\n\n" + correccion,  # Agrega al prompt el error que debe corregir.
            esquema,
            llamadas,  # Registra también las llamadas del reintento.
        )  # Segundo intento.
        usos.append(uso)  # Guarda el consumo del segundo intento.
        respuesta = TriageResponse.model_validate_json(texto_json or "")  # Valida de nuevo.
    except ValidationError:
        raise SystemExit("El proveedor no devolvió una respuesta válida tras dos intentos.")

motivo = revisar_salida(respuesta.answer, respuesta.actions)
if motivo:
    raise SystemExit(motivo)  # Evita mostrar una respuesta que pide credenciales.

latencia = perf_counter() - inicio  # Incluye el respaldo y el reintento si los hubo.
registrar_metrica(args.prompt, latencia, usos, llamadas)  # Guarda la métrica del ticket resuelto.
print(respuesta.model_dump_json(indent=2))  # Imprime únicamente la respuesta validada.
