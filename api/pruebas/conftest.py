"""Preparación común a todas las pruebas (pytest lee este archivo solo, antes que las demás)."""

from dotenv import load_dotenv

# Carga el .env para que las pruebas encuentren DATABASE_URL_PRUEBAS.
# Flask lo hace solo con "flask run", pero pytest no.
load_dotenv()
