# Amorfi — app de ventas y stock de la pizzería

App en la nube para registrar ventas, llevar el stock y ver la caja de la pizzería Amorfi.
La usan varias personas. Reemplaza dos Excels (ventas y stock) que obligaban a descontar el stock a mano.

## Reglas de trabajo (para Claude)

- Consultar SIEMPRE antes de realizar cualquier acción: crear, editar o borrar archivos,
  instalar dependencias o correr comandos que cambien algo. Leer y revisar sí se puede.
- Avanzar de a poco: un paso chico por vez (uno o pocos archivos), explicarlo y recién
  después proponer el siguiente. El usuario aprende mejor de a poco que de a mucho.
- NO tocar Git ni GitHub (ni init, ni commit, ni push, ni nada). Lo maneja el usuario.
- Todo en español: respuestas, comentarios, nombres de carpetas, archivos, variables y funciones.
  Solo quedan en inglés las palabras que exigen las herramientas (Flask, SQLAlchemy, etc.).
- Explicar qué se hizo y por qué al terminar cada paso.
- Al cerrar una etapa: actualizar la sección "Etapas" de este archivo.

## Estructura del proyecto

```
api/        → la API (Python + Flask)
web/        → el front (Vue), se crea después de la API
CLAUDE.md
```

Los archivos de referencia del negocio (carta, logo y planillas) están fuera del proyecto, en
`C:\Proyectos\Amorfi_referencias_respaldo`. Las planillas tienen datos reales: nunca van al repo.

## Ramas

- `main` siempre tiene código que funciona. Cada etapa se desarrolla en su propia rama.
- Nombre: `etapa-N/descripcion-corta`, en minúsculas y con guiones (ej.: `etapa-1/base-api`).
- Flujo: rama desde `main` → commits → Pull Request en GitHub → merge a `main` → borrar la rama.
- El usuario crea las ramas y hace los commits y PRs. Claude solo le recuerda crear la rama
  al empezar cada etapa y abrir el Pull Request al terminarla.

## Stack

- API: Python 3.13, Flask, SQLAlchemy 2, Alembic, Pydantic, flask-jwt-extended,
  Argon2, Flask-Limiter. Pruebas con pytest; calidad con ruff y mypy.
- Dependencias con uv (versiones fijas en uv.lock).
- Base de datos: PostgreSQL (local para desarrollar, en la nube en producción).
- Front (después de la API): Vue 3 + TypeScript + Vite.

## Arquitectura de la API (en capas)

```
rutas → servicios → repositorios → modelos
```

- **rutas**: reciben el pedido HTTP, validan la entrada con los esquemas, devuelven JSON. Sin lógica de negocio.
- **servicios**: casos de uso y reglas del negocio. Las reglas de cálculo (precios, promos)
  son funciones puras, sin base de datos, para poder probarlas solas.
- **repositorios**: única capa que habla con la base de datos.
- **modelos**: tablas de SQLAlchemy.
- **esquemas**: (no es una capa) la forma de los datos que entran y salen, con Pydantic.
- Cada capa solo usa la de abajo. Nunca una ruta habla directo con un repositorio.

## Roles

- **Administrador**: todo (precios, productos, usuarios y promos), además de lo del empleado.
- **Empleado**: vender, cargar producción, ver stock, manejar la caja (abrir, gastos, cerrar)
  y ver el historial. El resumen de unidades vendidas por producto es solo del administrador.
- Los permisos se verifican en la API, en cada ruta (no solo en el front).

## Seguridad (no negociable)

- Claves y contraseñas solo en variables de entorno (`.env`, nunca en el repo; sí `.env.ejemplo`).
- Contraseñas con hash Argon2. Nunca se guardan ni se muestran en texto plano.
- JWT en cookies httpOnly + Secure + SameSite, con protección CSRF.
  Acceso de 15 min + token de renovación; al cerrar sesión se invalida en el servidor.
- Login con límite de intentos. Sin registro abierto: los usuarios los crea un administrador.
- Toda entrada se valida (Pydantic) y la base se consulta solo con SQLAlchemy (sin SQL armado a mano).
- Errores al cliente sin detalles internos; el detalle va a los logs.

## Reglas del negocio

- Pizzas: precio en efectivo o por transferencia, según la carta.
- Miti miti: solo pizzas, cualquier par. (mitad de una + mitad de otra) redondeado hacia arriba
  a múltiplo de $500. No entra en promos.
- Cada pizza (y cada miti miti) se vende a la piedra o al molde: es obligatorio elegirlo y queda
  guardado en la venta. Mismo precio de las dos formas; no cambia las promos. El resumen por
  producto las separa.
- Empanadas: comunes $2200, especiales $2500 (Carne braseada, Cheeseburger, Bondiola,
  Atún). Precios editables.
  Docena $25000: 12 comunes (gustos mezclados) y solo en efectivo; por transferencia se cobran sueltas.
- Promos 1 a 8 de la carta: se detectan solas y se aplica la combinación más barata.
  Las promos 7 y 8 llevan empanadas comunes (cualquier combinación de gustos, nunca especiales).
  Las promos se guardan en la base: el administrador las crea, cambia sus precios o las
  desactiva. Lo que lleva una promo no se cambia: se desactiva y se crea otra.
  Una promo nueva se arma con productos de la carta (mínimo 2 unidades): pizzas y "otro" van
  con el producto puntual; empanadas, fatay y postres, por cantidad y a gusto. No se mezclan
  las dos formas en una categoría: otras promos dejarían de detectarse.
  El descuento manual se aplica después de las promos.
  En Vender también se eligen a mano: se elige la forma de cada pizza y los gustos de las
  empanadas, se suma lo que llevan y la promo se detecta sola (como siempre, la más barata).
- Postres: $6000 efectivo / $6500 transferencia. El resto, mismo precio en los dos medios.
- Fatay (de carne): $3500, mismo precio en los dos medios.
- Categoría "otro" para productos fijos fuera de la carta (bebidas, etc.).
- Producto libre con precio manual (adicionales, viandas, baño, etc.). Lo carga cualquier empleado;
  no va al catálogo, no entra en promos ni descuenta stock.
- Cada venta se cobra con los precios de efectivo, de transferencia o de crédito (lo elige el
  empleado). El pago puede dividirse entre efectivo y transferencia: las partes suman el total.
- Crédito (tarjeta): precio de transferencia + 10%, redondeado al peso, para todo el pedido
  (productos, miti miti, ítems libres y promos; la docena no). Se puede pagar una parte en efectivo
  y/o transferencia y el resto con crédito, todo a precio de crédito; algo tiene que ir con crédito.
  En la caja, lo cobrado con crédito suma a Mercado Pago.
- Descuento manual en pesos (cualquier empleado), nunca mayor que el subtotal.
- Venta: cliente y nota opcionales. Cada ítem guarda su nombre y el precio cobrado
  (si después cambia un precio, las ventas hechas no cambian).
- Las ventas no se borran: se anulan (cualquier empleado), y queda quién y cuándo.
  "Corregir" una venta = anularla y cargarla en Vender para cobrarla de nuevo con los cambios.
- Pedidos por cobrar (ej.: por WhatsApp, sin saber cómo van a pagar): se guardan sin cobrar
  y sin caja abierta, con cliente y nota opcionales. El stock se descuenta al guardarlos
  (se reserva) y vuelve si se cancelan. Mientras están pendientes se editan (agregar o
  sacar cosas). Los precios se calculan recién al cobrarlos: ahí se vuelven una venta de la
  caja abierta, con el medio que elijan. No son de ninguna caja: al cerrarla se avisa si
  quedan pendientes, pero se puede cerrar igual. Cualquier usuario los maneja.
- Comanda para la cocina: se imprime sin precios (impresora de tickets, rollo de 80 mm),
  agrupada por categoría (pizzas, empanadas, fatay, postres, otros), con un botón desde
  Vender (al guardar o cobrar), Por cobrar y el detalle de la venta. El resumen de la caja
  (abierta o cerrada, también desde el historial) se imprime en la misma impresora.
- Stock como movimientos (producción suma, venta resta, anulación devuelve); nunca se edita
  un número a mano. Solo llevan stock empanadas (comunes y especiales), fatay y postres:
  pizzas, "otro" e ítems libres no. Sin stock se puede vender igual (se arma en el momento):
  lo que falta se anota solo como producción, así el stock nunca queda negativo.
  La producción la carga cualquier usuario.
- Salidas: lo que sale del stock sin venderse (regalo o consumo del personal), con nota
  opcional. Se carga desde Stock (cualquier usuario), no toca la caja y, si no alcanza, lo que
  falta se anota como producción. Se anulan como las ventas (el stock vuelve).
- Los productos no se borran: se desactivan (para no romper el historial).
- El administrador puede cambiar la categoría de un producto, solo entre empanadas comunes,
  especiales, fatay y postres (pizzas y "otro" quedan fijas). El precio no cambia solo: se
  revisa aparte. De la categoría depende en qué promos entra.
- Caja: se abre al empezar la jornada con el efectivo y el saldo de Mercado Pago iniciales.
  Sin caja abierta no se cobra (sí se guardan pedidos por cobrar); nunca hay dos abiertas.
  Durante el día se cargan gastos e ingresos (plata que entra sin ser venta, ej.: alguien trae
  cambio), con descripción, monto y medio (efectivo o transferencia); se anulan como las
  ventas, no se borran. Los ingresos no suman a lo vendido.
  Debería haber, en cada medio: inicial + ventas vigentes + ingresos vigentes - gastos vigentes.
  Al cerrar se guarda una foto de esos números. Abrir, cargar gastos e ingresos y cerrar:
  cualquier usuario. Las ventas, los gastos y los ingresos de una caja cerrada ya no se anulan.

## Etapas

API: 1 Base · 2 Usuarios y login · 3 Catálogo · 4 Ventas · 5 Promos · 6 Stock y producción · 7 Historial y caja

Front: 8 Base y login · 9 Catálogo · 10 Ventas · 11 Stock y producción · 12 Historial, caja y usuarios

13 Publicar

**Estado:** Las 13 etapas están terminadas. La app está publicada y en uso: un solo servicio
gratis en Render (Oregon), que es la API y además sirve el front, con la base PostgreSQL en
Supabase (us-west-2). Cada merge a `main` se publica solo, y las migraciones se aplican al
arrancar. Después del uso se agregaron: vuelto, piedra o molde, crédito, pedidos por cobrar,
corregir ventas, elegir promos, ingresos de caja, comanda y ticket de caja para la impresora,
salidas de stock (regalos y consumo del personal), cambiar la categoría de un producto y crear
promos.
Mantenimiento: copia de seguridad semanal con `pg_dump` 17 (guía en el README) y cron-job.org
cada 10 minutos para que Render no se duerma.
