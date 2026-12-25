"""Pruebas del repositorio de usuarios, contra la base de pruebas."""

import pytest
from sqlalchemy.exc import IntegrityError

from amorfi.modelos import Rol, Usuario
from amorfi.repositorios import usuarios

pytestmark = pytest.mark.usefixtures("bd")


def nuevo_usuario(nombre_usuario: str, nombre: str = "Persona de prueba") -> Usuario:
    # El hash no importa en estas pruebas: no se verifica ninguna contraseña.
    return Usuario(
        nombre_usuario=nombre_usuario,
        nombre=nombre,
        hash_contrasena="hash-de-prueba",
        rol=Rol.EMPLEADO,
    )


def test_agregar_le_asigna_id_y_valores_por_defecto() -> None:
    usuario = usuarios.agregar(nuevo_usuario("ana"))

    assert usuario.id is not None
    assert usuario.activo is True
    assert usuario.creado_en is not None


def test_buscar_por_nombre_usuario() -> None:
    usuarios.agregar(nuevo_usuario("ana"))

    encontrado = usuarios.buscar_por_nombre_usuario("ana")

    assert encontrado is not None
    assert encontrado.nombre_usuario == "ana"


def test_buscar_un_nombre_que_no_existe_devuelve_none() -> None:
    assert usuarios.buscar_por_nombre_usuario("nadie") is None


def test_buscar_por_id() -> None:
    usuario = usuarios.agregar(nuevo_usuario("ana"))

    assert usuarios.buscar_por_id(usuario.id) is usuario
    assert usuarios.buscar_por_id(999_999) is None


def test_listar_ordena_por_nombre() -> None:
    usuarios.agregar(nuevo_usuario("zoe", nombre="Zoe"))
    usuarios.agregar(nuevo_usuario("ana", nombre="Ana"))

    assert [u.nombre for u in usuarios.listar()] == ["Ana", "Zoe"]


def test_la_base_rechaza_un_nombre_usuario_repetido() -> None:
    usuarios.agregar(nuevo_usuario("ana"))

    with pytest.raises(IntegrityError):
        usuarios.agregar(nuevo_usuario("ana"))


def test_la_base_rechaza_un_nombre_usuario_con_mayusculas() -> None:
    with pytest.raises(IntegrityError):
        usuarios.agregar(nuevo_usuario("Ana"))
