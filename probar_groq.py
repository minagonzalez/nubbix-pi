import os  # Permite leer la clave desde una variable de entorno.

from dotenv import load_dotenv  # Carga las variables del archivo .env.
from groq import Groq  # Importa el cliente de Groq.

load_dotenv()  # Lee el .env del proyecto.
api_key = os.getenv("GROQ_API_KEY")  # Obtiene la clave sin imprimirla.

if not api_key:
    raise SystemExit("Falta GROQ_API_KEY en el archivo .env")

cliente = Groq(api_key=api_key)  # Prepara el cliente con tu clave.
respuesta = cliente.chat.completions.create(
    model="openai/gpt-oss-20b",  # Elige el modelo que Groq va a ejecutar.
    messages=[
        {"role": "system", "content": "Respondé en una frase breve en español."},
        {"role": "user", "content": "Me cobraron dos veces este mes."},
    ],  # Separa las instrucciones del texto del ticket.
)

print(respuesta.choices[0].message.content)  # Muestra el texto de la primera respuesta.