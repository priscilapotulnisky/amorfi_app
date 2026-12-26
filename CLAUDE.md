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
- Empanadas: comunes $2200, especiales $2500 (Carne braseada, Cheeseburger, Bondiola). Precios editables.
  Docena $25000: 12 comunes (gustos mezclados) y solo en efectivo; por transferencia se cobran sueltas.
- Promos 1 a 8 de la carta: se detectan solas y se aplica la combinación más barata.
  Las promos 7 y 8 llevan empanadas comunes (cualquier combinación de gustos, nunca especiales).
  Las promos se guardan en la base: el administrador cambia sus precios o las desactiva.
  El descuento manual se aplica después de las promos.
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
- Stock como movimientos (producción suma, venta resta, anulación devuelve); nunca se edita
  un número a mano. Solo llevan stock empanadas (comunes y especiales), fatay y postres:
  pizzas, "otro" e ítems libres no. Sin stock se puede vender igual (se arma en el momento):
  lo que falta se anota solo como producción, así el stock nunca queda negativo.
  La producción la carga cualquier usuario.
- Los productos no se borran: se desactivan (para no romper el historial).
- Caja: se abre al empezar la jornada con el efectivo y el saldo de Mercado Pago iniciales.
  Sin caja abierta no se vende; nunca hay dos abiertas. Durante el día se cargan gastos
  (descripción, monto, efectivo o transferencia); se anulan como las ventas, no se borran.
  Debería haber, en cada medio: inicial + ventas vigentes - gastos vigentes. Al cerrar se
  guarda una foto de esos números. Abrir, cargar gastos y cerrar: cualquier usuario.
  Las ventas y los gastos de una caja cerrada ya no se anulan.

## Etapas

API: 1 Base · 2 Usuarios y login · 3 Catálogo · 4 Ventas · 5 Promos · 6 Stock y producción · 7 Historial y caja

Front: 8 Base y login · 9 Catálogo · 10 Ventas · 11 Stock y producción · 12 Historial, caja y usuarios

13 Publicar

**Estado:** Etapas 1 a 11 terminadas: la API está completa y el front tiene la base, el login, la carta
(con la edición de productos, precios y promos), la pantalla de vender (abrir caja, armar el pedido
con stock, miti miti e ítems libres, total con promos y cobro) y la de stock (ver y cargar producción).
Sigue la etapa 12 (Front: Historial, caja y usuarios).
