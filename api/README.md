# API de Amorfi

API en Python + Flask de la app de ventas y stock de la pizzería.
Las reglas del proyecto y la arquitectura están en [CLAUDE.md](../CLAUDE.md).

## Qué hace falta

- Python 3.13
- [uv](https://docs.astral.sh/uv/) (maneja el entorno y las dependencias)
- PostgreSQL 16

## Puesta en marcha

Todos los comandos se corren desde la carpeta `api/`.

### 1. Instalar las dependencias

```bash
uv sync
```

Crea el entorno virtual `.venv` e instala exactamente las versiones de `uv.lock`.

### 2. Crear las bases de datos

En `psql`, conectado como `postgres`, crear un usuario propio de la app (sin permisos
de administrador) y dos bases: una para desarrollar y otra para las pruebas.

```sql
CREATE ROLE amorfi_app LOGIN;
\password amorfi_app
CREATE DATABASE amorfi_desarrollo OWNER amorfi_app;
CREATE DATABASE amorfi_pruebas OWNER amorfi_app;
```

`\password` pide la contraseña sin que quede escrita en el historial.

### 3. Configurar el `.env`

Copiar `.env.ejemplo` como `.env` y completar los valores. Cada uno está explicado en el
archivo. El `.env` tiene claves: **nunca se sube al repo** (ya está en `.gitignore`).

Para generar la `SECRET_KEY`:

```bash
uv run python -c "import secrets; print(secrets.token_urlsafe(48))"
```

La base de pruebas tiene que tener "prueba" en el nombre: es un seguro para que las
pruebas nunca borren datos de otra base.

### 4. Aplicar las migraciones

```bash
uv run flask --app "amorfi:crear_app()" db upgrade
```

Deja las tablas de la base al día. Más comandos en [migraciones/README](migraciones/README).

### 5. Crear el primer administrador

No hay registro abierto: el primer usuario se crea desde la terminal. Los demás los crea
un administrador desde la app.

```bash
uv run flask --app "amorfi:crear_app()" crear-administrador
```

Pide el nombre de usuario, el nombre y la contraseña (dos veces, sin mostrarla en
pantalla). La contraseña tiene que tener al menos 12 caracteres.

### 6. Levantar la API

```bash
uv run flask --app "amorfi:crear_app()" run --debug
```

Para probar que anda: <http://127.0.0.1:5000/api/salud> responde `{"estado": "ok"}`.

## Pruebas y calidad del código

```bash
uv run pytest        # pruebas
uv run ruff check    # errores comunes y malas prácticas
uv run ruff format   # da formato al código
uv run mypy          # revisa los tipos
```

Antes de cada commit conviene que los cuatro pasen.

## Estructura

```
api/
├── src/amorfi/
│   ├── __init__.py        → crear_app(): arma la aplicación
│   ├── configuracion.py   → configuración por entorno (desarrollo, pruebas, producción)
│   ├── autenticacion.py   → sesiones con JWT y permisos por rol (@requiere_rol)
│   ├── comandos.py        → comandos de la terminal (crear-administrador)
│   ├── extensiones.py     → base de datos, migraciones, JWT y límite de intentos
│   ├── errores.py         → todos los errores salen en JSON con el mismo formato
│   ├── seguridad.py       → cabeceras de seguridad y límite de tamaño de los pedidos
│   ├── rutas/             → reciben el pedido HTTP y devuelven JSON
│   ├── servicios/         → casos de uso y reglas del negocio
│   ├── repositorios/      → la única capa que habla con la base
│   ├── modelos/           → las tablas (SQLAlchemy)
│   └── esquemas/          → la forma de los datos que entran y salen (Pydantic)
├── migraciones/           → los cambios de la base, en orden (Alembic)
├── pruebas/               → pruebas con pytest
├── .env.ejemplo           → modelo del .env
└── pyproject.toml         → dependencias y configuración de las herramientas
```

## Entornos

La variable `ENTORNO` elige la configuración: `desarrollo`, `pruebas` o `produccion`.
Si no se indica, se usa `produccion`, que es la más estricta: por ejemplo, exige una
`SECRET_KEY` larga. Así, si alguien se olvida de configurarla, la app falla en vez de
arrancar con una configuración insegura.
