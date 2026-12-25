"""Los productos de la carta de Amorfi, para cargarlos con "flask cargar-carta".

Son los precios públicos de la carta. Después de cargarlos, los precios se cambian
desde la app: este archivo solo se usa para la carga inicial.
"""

from amorfi.modelos import Categoria
from amorfi.servicios.productos import DatosDeProducto


def pizza(nombre: str, efectivo: int, transferencia: int, ingredientes: str) -> DatosDeProducto:
    return DatosDeProducto(nombre, Categoria.PIZZA, efectivo, transferencia, ingredientes)


def postre(nombre: str, ingredientes: str) -> DatosDeProducto:
    # Todos los postres valen lo mismo.
    return DatosDeProducto(nombre, Categoria.POSTRE, 6000, 6500, ingredientes)


def empanada_comun(nombre: str) -> DatosDeProducto:
    return DatosDeProducto(nombre, Categoria.EMPANADA_COMUN, 2200, 2200)


def empanada_especial(nombre: str) -> DatosDeProducto:
    return DatosDeProducto(nombre, Categoria.EMPANADA_ESPECIAL, 2500, 2500)


PIZZAS = [
    pizza("Muzzarella", 8000, 8500, "salsa, muzzarella, aceitunas, orégano"),
    pizza("Fugazzeta", 8500, 9000, "cebolla, muzzarella, aceitunas, orégano"),
    pizza("Especial", 9000, 9500, "salsa, jamón, muzzarella, morrón, aceitunas, orégano"),
    pizza(
        "Napolitana", 9500, 10000, "salsa, muzzarella, tomate, albahaca, ajo, aceitunas, orégano"
    ),
    pizza("Espinaca", 9500, 10000, "salsa, muzzarella, espinaca, aceitunas, orégano"),
    pizza("Roquefort", 9500, 10000, "salsa, muzzarella, roquefort, aceitunas, orégano"),
    pizza(
        "4 quesos",
        10000,
        10500,
        "salsa, muzzarella, roquefort, provolone, parmesano, aceitunas, orégano",
    ),
    pizza(
        "Panceta", 10000, 10500, "salsa, muzzarella, panceta ahumada, morrón, aceitunas, orégano"
    ),
    pizza("Calabresa", 10500, 11000, "salsa, muzzarella, longaniza, morrón, aceitunas, orégano"),
    pizza("Verdeo", 8500, 9000, "salsa, muzzarella, verdeo, aceitunas, orégano"),
    pizza(
        "Primavera",
        10500,
        11000,
        "salsa, muzzarella, tomate, huevo, albahaca, ajo, aceitunas, orégano",
    ),
    pizza("Cantimpalo", 10500, 11000, "salsa, muzzarella, cantimpalo, morrón, aceitunas, orégano"),
    pizza(
        "Cebolla y roquefort", 10500, 11000, "cebolla, muzzarella, roquefort, aceitunas, orégano"
    ),
    pizza(
        "Jamón y ananá",
        13500,
        14000,
        "salsa, jamón, muzzarella, rodajas de ananá, morrón, aceitunas negras, orégano",
    ),
    pizza(
        "Jamón crudo y rúcula",
        13500,
        14000,
        "salsa, muzzarella, jamón crudo, rúcula, aceitunas negras, orégano",
    ),
    pizza(
        "Palmitos", 12500, 13000, "salsa, muzzarella, palmitos, morrón, aceitunas negras, orégano"
    ),
    pizza(
        "Panceta y cheddar",
        12500,
        13000,
        "salsa, muzzarella, cheddar, panceta, morrón, aceitunas, orégano",
    ),
    pizza("Hot dog", 11000, 11500, "salsa, muzzarella, salchichas, papas pay, aceitunas, orégano"),
    pizza(
        "Cheddar y papas pay",
        11000,
        11500,
        "salsa, muzzarella, cheddar, aceitunas, papas pay, orégano",
    ),
    pizza(
        "Rúcula y parmesano",
        9500,
        10000,
        "salsa, muzzarella, rúcula, parmesano, aceitunas, orégano",
    ),
    pizza(
        "Napolitana c/jamón",
        11000,
        11500,
        "salsa, jamón, muzzarella, tomate, albahaca, ajo, aceitunas, orégano",
    ),
]

EMPANADAS_COMUNES = [
    empanada_comun(nombre)
    for nombre in (
        "Carne",
        "Pollo",
        "Jamón y queso",
        "Roquefort",
        "Cebolla",
        "Cebolla y roquefort",
        "Panceta y ciruela",
        "Espinaca",
        "Roquefort y nuez",
        "Calabresa",
        "Cantimpalo",
        "Capresse",
        "Atún",
        "Humita",
        "Jamón, queso y ananá",
    )
]

EMPANADAS_ESPECIALES = [
    empanada_especial(nombre) for nombre in ("Carne braseada", "Cheeseburger", "Bondiola")
]

FATAY = [DatosDeProducto("Fatay de carne", Categoria.FATAY, 3500, 3500)]

POSTRES = [
    postre("Tiramisú", "base de vainillas, café, queso mascarpone, crema de leche"),
    postre("Chocotorta", "base de chocolinas, café, queso crema, dulce de leche"),
    postre("Matilda", "base de bizcochuelo de chocolate, almíbar, crema bariloche"),
    postre(
        "Cheesecake",
        "base de galletitas sabor vainilla, manteca, crema de leche, queso crema, "
        "mermelada de frutos rojos",
    ),
    postre(
        "Chajá",
        "base de bizcochuelo de vainilla, almíbar, dulce de leche, merengue, crema de leche, "
        "duraznos",
    ),
    postre("Oreo", "base de galletitas oreo, dulce de leche, crema de leche"),
    postre("Borracho", "base de vainillas, moscato, postre de vainilla, postre de chocolate"),
]

# Toda la carta, en el orden en que se carga.
CARTA = [*PIZZAS, *EMPANADAS_COMUNES, *EMPANADAS_ESPECIALES, *FATAY, *POSTRES]
