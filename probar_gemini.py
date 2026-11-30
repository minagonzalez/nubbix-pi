import os  # Permite leer variables de entorno.

from dotenv import load_dotenv  # Carga las variables del archivo .env.
from google import genai  # Importa el cliente oficial de Gemini.

load_dotenv()  # Carga el .env para que Python pueda leer GEMINI_API_KEY.
api_key = os.getenv("GEMINI_API_KEY")  # Lee la clave sin mostrarla.

if not api_key:  # Comprueba que la variable exista y tenga un valor.
    raise SystemExit("Falta GEMINI_API_KEY en el archivo .env")

client = genai.Client(api_key=api_key)  # Prepara el cliente con tu clave.

respuesta = client.models.generate_content(  # Envía la consulta a Gemini.
    model="gemini-3.1-flash-lite",  # Elige el modelo que va a responder.
    contents="Respondé en una frase al ticket: Me cobraron dos veces este mes.",
)

print(respuesta.text)  # Muestra el texto que devolvió Gemini.