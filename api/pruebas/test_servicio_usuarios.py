"""Pruebas del servicio de usuarios, contra la base de pruebas."""

import pytest

from amorfi.modelos import Rol
from amorfi.repositorios import transaccion, usuarios
from amorfi.servicios.contrasenas import verificar_contrasena
from amorfi.servicios.usuarios import (
    LARGO_MAXIMO_CONTRASENA,
    LARGO_MINIMO_CONTRASENA,
    ContrasenaMuyCorta,
    ContrasenaMuyLarga,
    NombreDeUsuarioEnUso,
    crear_usuario,
    normalizar_nombre_usuario,
)

pytestmark = pytest.mark.usefixtures("bd")

CONTRASENA = "una contraseña de prueba"


def test_normalizar_nombre_usuario() -> None:
    assert normalizar_nombre_usuario("  Priscila ") == "priscila"


def test_crear_usuario_guarda_los_datos_normalizados() -> None:
    usuario = crear_usuario("  Ana ", " Ana López ", CONTRASENA, Rol.ADMINISTRADOR)

    assert usuario.nombre_usuario == "ana"
    assert usuario.nombre == "Ana López"
    assert usuario.rol is Rol.ADMINISTRADOR
    assert usuario.activo is True


def test_crear_usuario_guarda_solo_el_hash() -> None:
    usuario = crear_usuario("ana", "Ana", CONTRASENA, Rol.EMPLEADO)

    assert usuario.hash_contrasena != CONTRASENA
    assert verificar_contrasena(usuario.hash_contrasena, CONTRASENA)


def test_crear_usuario_confirma_los_cambios() -> None:
    crear_usuario("ana", "Ana", CONTRASENA, Rol.EMPLEADO)

    # Si no se hubiera confirmado, deshacer lo borraría.
    transaccion.deshacer()

    assert usuarios.buscar_por_nombre_usuario("ana") is not None


def test_no_se_puede_repetir_un_nombre_usuario_aunque_cambien_mayusculas() -> None:
    crear_usuario("ana", "Ana", CONTRASENA, Rol.EMPLEADO)

    with pytest.raises(NombreDeUsuarioEnUso):
        crear_usuario("ANA", "Otra Ana", CONTRASENA, Rol.EMPLEADO)


def test_rechaza_una_contrasena_mas_corta_que_el_minimo() -> None:
    with pytest.raises(ContrasenaMuyCorta):
        crear_usuario("ana", "Ana", "x" * (LARGO_MINIMO_CONTRASENA - 1), Rol.EMPLEADO)

    assert usuarios.buscar_por_nombre_usuario("ana") is None


def test_acepta_una_contrasena_del_largo_minimo() -> None:
    usuario = crear_usuario("ana", "Ana", "x" * LARGO_MINIMO_CONTRASENA, Rol.EMPLEADO)

    assert usuario.id is not None


def test_rechaza_una_contrasena_mas_larga_que_el_maximo() -> None:
    with pytest.raises(ContrasenaMuyLarga):
        crear_usuario("ana", "Ana", "x" * (LARGO_MAXIMO_CONTRASENA + 1), Rol.EMPLEADO)


def test_dos_creaciones_a_la_vez_dan_el_mismo_error(monkeypatch: pytest.MonkeyPatch) -> None:
    crear_usuario("ana", "Ana", CONTRASENA, Rol.EMPLEADO)
    # Simula que la otra creación todavía no se veía al revisar: la búsqueda no
    # encuentra nada y tiene que frenarlo la regla de la base.
    monkeypatch.setattr(usuarios, "buscar_por_nombre_usuario", lambda _nombre: None)

    with pytest.raises(NombreDeUsuarioEnUso):
        crear_usuario("ana", "Ana", CONTRASENA, Rol.EMPLEADO)
