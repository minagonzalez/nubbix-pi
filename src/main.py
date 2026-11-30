import argparse  # Lee los argumentos que se pasan por la terminal.
from typing import Literal  # Permite especificar una lista de valores válidos.

from pydantic import BaseModel, Field  # BaseModel valida datos y Field agrega restricciones.


class TriageResponse(BaseModel):  # Define la estructura de la respuesta que Pydantic valida.
    answer: str  # La respuesta al cliente es un texto.
    confidence: float = Field(ge=0, le=1)  # La confianza es un número entre 0 y 1 inclusive.
    category: Literal["billing", "technical", "account", "other"]  # Solo acepta estas cuatro categorías.
    actions: list[str]  # Las acciones sugeridas son una lista de textos.


def generar_respuesta(ticket):  # Recibe el texto del ticket y arma los datos de ejemplo.
    return {  # Devuelve un diccionario con los cuatro campos del contrato.
        "answer": f"Vamos a revisar tu consulta: {ticket}",  # La f inserta el texto del ticket.
        "confidence": 0.95,  # Usa una confianza fija para esta prueba.
        "category": "billing",  # Usa facturación como categoría fija para esta prueba.
        "actions": ["Revisar los cargos de la suscripción"],  # Sugiere una acción de ejemplo.
    }  # Cierra el diccionario.


parser = argparse.ArgumentParser(description="Clasifica un ticket de Nubbix")  # Prepara la CLI y su descripción de ayuda.
parser.add_argument("ticket", help="Texto del ticket de soporte")  # Define el texto del ticket como argumento obligatorio.
args = parser.parse_args()  # Lee los argumentos de la terminal y guarda el ticket en args.ticket.

datos = generar_respuesta(args.ticket)  # Genera los datos simulados con el ticket de la terminal.
respuesta = TriageResponse(**datos)  # ** pasa las claves como argumentos con nombre y Pydantic valida los valores.

print(respuesta.model_dump_json(indent=2))  # Convierte la respuesta a JSON con sangría de dos espacios y la imprime.
