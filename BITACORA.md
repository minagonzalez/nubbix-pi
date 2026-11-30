# Bitácora del proyecto integrador de Nubbix

Estamos preparando el PI del Módulo 1. El objetivo del primer entregable es una CLI que reciba un ticket de soporte y devuelva JSON validado. Hasta ahora quedó listo el entorno para escribirla.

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

## Próximo paso

Crear `src/main.py` y probar una consulta por terminal con una respuesta simulada. Usaremos un caso válido y otro con `confidence=1.5` para ver cómo Pydantic acepta o rechaza la respuesta antes de conectar las APIs.
