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

## Estado

En desarrollo. La API está terminada y el front tiene todas sus pantallas: inicio, vender
(con pedidos por cobrar), stock, caja, historial, resumen, carta y usuarios. Falta publicarla. El detalle de las etapas está en [CLAUDE.md](CLAUDE.md).
