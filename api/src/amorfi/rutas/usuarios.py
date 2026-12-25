"""Rutas de la administración de usuarios. Todas son solo para administradores."""

from flask import Blueprint, Response, jsonify
from flask_jwt_extended import get_current_user

from amorfi.autenticacion import requiere_rol
from amorfi.errores import DatosInvalidos, respuesta_de_error
from amorfi.esquemas.usuarios import (
    DatosDeCambioDeUsuario,
    DatosDeContrasenaNueva,
    DatosDeUsuarioNuevo,
    UsuarioDetalle,
)
from amorfi.modelos import Rol, Usuario
from amorfi.rutas.validacion import validar_json
from amorfi.servicios import usuarios as servicio_usuarios

usuarios = Blueprint("usuarios", __name__)


def usuario_no_encontrado() -> tuple[Response, int]:
    return respuesta_de_error("usuario_no_encontrado", "No existe ese usuario.", 404)


def detalle(usuario: Usuario) -> dict[str, object]:
    """Los datos de un usuario listos para JSON (nunca el hash)."""
    return UsuarioDetalle.model_validate(usuario).model_dump(mode="json")


@usuarios.get("/usuarios")
@requiere_rol(Rol.ADMINISTRADOR)
def listar_usuarios() -> Response:
    """Todos los usuarios, activos e inactivos."""
    return jsonify([detalle(usuario) for usuario in servicio_usuarios.listar_usuarios()])


@usuarios.post("/usuarios")
@requiere_rol(Rol.ADMINISTRADOR)
def crear_usuario() -> tuple[Response, int]:
    """Crea un usuario. Responde 201 con sus datos, o 409 si el nombre ya existe."""
    datos = validar_json(DatosDeUsuarioNuevo)

    try:
        usuario = servicio_usuarios.crear_usuario(
            datos.nombre_usuario, datos.nombre, datos.contrasena, datos.rol
        )
    except servicio_usuarios.NombreDeUsuarioEnUso as error:
        # 409 "conflicto": el pedido está bien armado, pero choca con lo que ya existe.
        return respuesta_de_error("nombre_usuario_en_uso", str(error), 409)
    except (servicio_usuarios.ContrasenaMuyCorta, servicio_usuarios.ContrasenaMuyLarga):
        # El esquema ya controla el largo; esto es por si algún día dejan de coincidir.
        raise DatosInvalidos(["contrasena"]) from None

    # 201 "creado".
    return jsonify(detalle(usuario)), 201


@usuarios.patch("/usuarios/<int:id_usuario>")
@requiere_rol(Rol.ADMINISTRADOR)
def modificar_usuario(id_usuario: int) -> Response | tuple[Response, int]:
    """Cambia el nombre, el rol o el estado de un usuario (solo lo que se mande)."""
    datos = validar_json(DatosDeCambioDeUsuario)
    quien_modifica: Usuario = get_current_user()

    try:
        usuario = servicio_usuarios.modificar_usuario(
            id_usuario,
            id_de_quien_modifica=quien_modifica.id,
            nombre=datos.nombre,
            rol=datos.rol,
            activo=datos.activo,
        )
    except servicio_usuarios.UsuarioNoEncontrado:
        return usuario_no_encontrado()
    except servicio_usuarios.NoPuedeQuitarseSusPermisos as error:
        return respuesta_de_error("no_puede_quitarse_permisos", str(error), 409)

    return jsonify(detalle(usuario))


@usuarios.put("/usuarios/<int:id_usuario>/contrasena")
@requiere_rol(Rol.ADMINISTRADOR)
def cambiar_contrasena(id_usuario: int) -> Response | tuple[Response, int]:
    """Le pone una contraseña nueva a un usuario y corta sus sesiones abiertas."""
    datos = validar_json(DatosDeContrasenaNueva)

    try:
        servicio_usuarios.cambiar_contrasena(id_usuario, datos.contrasena)
    except servicio_usuarios.UsuarioNoEncontrado:
        return usuario_no_encontrado()
    except (servicio_usuarios.ContrasenaMuyCorta, servicio_usuarios.ContrasenaMuyLarga):
        raise DatosInvalidos(["contrasena"]) from None

    return Response(status=204)  # Salió bien y no hay nada que devolver.
