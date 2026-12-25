"""Rutas de la administración de usuarios. Todas son solo para administradores."""

from flask import Blueprint, Response, jsonify

from amorfi.autenticacion import requiere_rol
from amorfi.errores import DatosInvalidos, respuesta_de_error
from amorfi.esquemas.usuarios import DatosDeUsuarioNuevo, UsuarioDetalle
from amorfi.modelos import Rol, Usuario
from amorfi.rutas.validacion import validar_json
from amorfi.servicios import usuarios as servicio_usuarios

usuarios = Blueprint("usuarios", __name__)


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
