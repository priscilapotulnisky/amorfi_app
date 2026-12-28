# Amorfi

App web para la pizzería Amorfi: registrar ventas, llevar el stock de empanadas y comidas, y ver la caja del día.

Reemplaza dos planillas de Excel (ventas y stock) que obligaban a descontar el stock a mano. Con la app,
cada venta descuenta el stock sola y los precios y promos se calculan automáticamente.

## Qué va a hacer

- **Ventas:** armar el pedido, elegir efectivo o transferencia y calcular el total, las promos y el vuelto.
- **Catálogo:** la carta con sus precios, editable.
- **Stock y producción:** cargar desde el celular lo que se produce; las ventas lo descuentan.
- **Historial y caja:** las ventas de cada día, separadas por medio de pago.
- **Usuarios con roles:** administrador y empleado, cada uno con sus permisos.

## Cómo está hecha

| Parte | Tecnología |
| --- | --- |
| API | Python 3.13 + Flask, en capas (rutas → servicios → repositorios → modelos) |
| Base de datos | PostgreSQL + SQLAlchemy, con migraciones de Alembic |
| Sesiones | JWT en cookies seguras (httpOnly), con protección CSRF |
| Front | Vue 3 + TypeScript + Vite, con Vue Router y Pinia |

```
api/   → la API
web/   → el front
```

## Para desarrollar

Cada parte tiene sus pasos de instalación y sus comandos:

- La API: [api/README.md](api/README.md)
- El front: [web/README.md](web/README.md)

Mientras se desarrolla se levantan las dos (en terminales separadas): el front le pasa a la API
todo lo que empieza con `/api`.

## Publicar (Render + Supabase, gratis)

La app se publica como **un solo servicio en Render** (la API, que además sirve el front ya
armado) y la base de datos va en **Supabase**. Los dos tienen plan gratis. La configuración de
Render está en [render.yaml](render.yaml).

```
navegador ──► Render (app web, Oregon) ──► Supabase (PostgreSQL, Oregon)
```

Lo que hay que saber del plan gratis:

- **Render se duerme** después de 15 minutos sin visitas: la primera entrada después tarda
  alrededor de un minuto. Se evita con el paso 4.
- **Supabase pausa el proyecto** si pasa una semana sin uso (se reactiva desde su panel).
- **Supabase gratis no deja bajar sus copias de seguridad**: las hacés vos (paso 5).

> **Nunca** pegues la contraseña de la base ni la dirección completa en un chat, un mail o
> un archivo del repo.

### 0. Antes de empezar

- El código a publicar tiene que estar en `main` (Render publica desde ahí, cada vez que cambia).
- Una cuenta de GitHub con acceso al repo.

### 1. La base de datos en Supabase

1. Entrá a [supabase.com](https://supabase.com) y creá una cuenta (podés entrar con GitHub).
2. Creá un proyecto nuevo:
   - **Nombre:** `amorfi`.
   - **Database Password:** usá el botón para generarla y **guardala** en un lugar seguro (un
     gestor de contraseñas). Mejor que tenga solo letras y números: otros símbolos hay que
     escribirlos de otra forma dentro de la dirección.
   - **Region:** Americas. Supabase elige la zona: la base de Amorfi quedó en `us-west-2`
     (Oregon), y por eso la app en Render también está en Oregon (`region` en `render.yaml`).
     Si algún día se crea otro proyecto en otra zona, hay que cambiar esa línea antes de crear
     el servicio en Render (después no se puede cambiar).
   - Si ofrece la opción **Data API**, desactivala: la app habla con la base directamente y
     no la necesita (así las tablas no quedan expuestas por otro camino).
3. Cuando el proyecto esté listo, tocá **Connect** (arriba) y buscá la dirección del
   **Session pooler**. Es la que funciona desde Render. Tiene esta forma:
   ```
   postgresql://postgres.xxxxxxxx:[YOUR-PASSWORD]@aws-0-us-west-2.pooler.supabase.com:5432/postgres
   ```
   Supabase muestra otras dos que **no** sirven: la que empieza con `db.` (conexión directa,
   solo por IPv6, que Render no tiene) y la del puerto `6543` con `?pgbouncer=true`
   (Transaction pooler, para otras herramientas). La buena es la de `pooler.supabase.com` y
   puerto **5432**.
4. Reemplazá `[YOUR-PASSWORD]` (con los corchetes) por la contraseña del punto 2. Esa es la
   **dirección de la base**: la vas a usar en los pasos 2, 3 y 5.

### 2. La app en Render

1. Entrá a [render.com](https://render.com) y creá una cuenta **entrando con GitHub**.
2. Tocá **New → Blueprint** y elegí el repo de Amorfi (si no aparece, dale permiso a Render
   para verlo desde el enlace que muestra).
3. Render lee `render.yaml` y muestra el servicio `amorfi`. Te va a pedir **DATABASE_URL**:
   pegá la dirección de la base del paso 1. La `SECRET_KEY` la inventa Render sola.
4. Confirmá. El primer deploy tarda unos minutos: arma el front, instala la API, **crea las
   tablas** en Supabase y arranca.
5. Cuando diga **Live**, entrá a la dirección que muestra (algo como
   `https://amorfi.onrender.com`). Tiene que aparecer la pantalla de login.

Desde ahí, cada merge a `main` se publica solo.

### 3. Los datos iniciales (desde tu compu)

El plan gratis de Render no tiene consola, así que los comandos se corren en tu compu, apuntando
a la base de Supabase. En PowerShell, desde la carpeta `api/`:

```powershell
# Pide la dirección de la base sin que quede guardada en el historial.
$env:DATABASE_URL = Read-Host "Dirección de la base de Supabase"

uv run flask --app "amorfi:crear_app()" crear-administrador
uv run flask --app "amorfi:crear_app()" cargar-carta
uv run flask --app "amorfi:crear_app()" cargar-promos

# Listo: se olvida la dirección (o cerrá la ventana de PowerShell).
Remove-Item Env:DATABASE_URL
```

Mientras `DATABASE_URL` esté cargada así, los comandos usan Supabase en vez de la base de tu
compu (lo que se escribe en la terminal tiene prioridad sobre el `.env`). Los comandos de
carga se pueden repetir: lo que ya existe no se duplica.

Después entrá a la app con el administrador, revisá la carta y creá los usuarios del resto.

### 4. Que no se duerma (opcional)

1. Creá una cuenta en [cron-job.org](https://cron-job.org) (gratis).
2. Creá un cronjob que visite `https://<tu-app>.onrender.com/api/salud` **cada 10 minutos**.

Con eso Render nunca llega a los 15 minutos sin visitas. Entra en las 750 horas gratis por mes
(una app prendida todo el mes usa unas 744).

### 5. Copias de seguridad

Supabase gratis no deja bajar sus copias, así que conviene hacer una **una vez por semana** (y
antes de cualquier cambio grande) y guardarla fuera de la compu (Google Drive, un pendrive).

**Una sola vez:** instalá las herramientas de PostgreSQL 17 (Supabase usa la 17, y `pg_dump`
tiene que ser de la misma versión o más nueva). Bajá el instalador para Windows desde
[postgresql.org/download/windows](https://www.postgresql.org/download/windows/) y, en la lista
de componentes, marcá **solo "Command Line Tools"**: no instala otro servidor ni toca tu
PostgreSQL 16.

**Para hacer una copia** (PowerShell, en la carpeta donde la quieras guardar):

```powershell
$env:DATABASE_URL = Read-Host "Dirección de la base de Supabase"
$fecha = Get-Date -Format "yyyy-MM-dd"

& "C:\Program Files\PostgreSQL\17\bin\pg_dump.exe" --format=custom --no-owner --no-privileges `
  --schema=public --file="amorfi-$fecha.dump" $env:DATABASE_URL

Remove-Item Env:DATABASE_URL
```

Queda un archivo `amorfi-AAAA-MM-DD.dump` con todas las tablas de la app.

**Para restaurar una copia** (reemplaza lo que haya en la base por lo de la copia: hacelo solo
si se perdió algo, y mejor con una copia nueva hecha justo antes):

```powershell
$env:DATABASE_URL = Read-Host "Dirección de la base de Supabase"

& "C:\Program Files\PostgreSQL\17\bin\pg_restore.exe" --clean --if-exists --no-owner `
  --no-privileges --dbname=$env:DATABASE_URL "amorfi-AAAA-MM-DD.dump"

Remove-Item Env:DATABASE_URL
```

## Estado

Publicada y en uso diario en la pizzería. Tiene todas sus pantallas: inicio, vender (con
pedidos por cobrar), stock (con producción y salidas), caja (con gastos, ingresos y el ticket
del cierre), historial, resumen, carta y usuarios. La guía de arriba sirve para volver a
publicarla desde cero si hiciera falta. El detalle de las etapas está en [CLAUDE.md](CLAUDE.md).
