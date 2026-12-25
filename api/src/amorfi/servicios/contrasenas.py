"""Hash y verificación de contraseñas con Argon2.

Un hash es de una sola vía: a partir de la contraseña se calcula el hash, pero del
hash no se puede volver a la contraseña. Por eso en la base se guarda solo el hash,
y para verificar se calcula de nuevo y se compara.
"""

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

# Con los valores por defecto de la librería, que siguen la recomendación oficial
# de Argon2 (RFC 9106). Se crea una sola vez y se reutiliza.
_hasheador = PasswordHasher()


def hashear_contrasena(contrasena: str) -> str:
    """Devuelve el hash que se guarda en la base.

    Cada vez lleva una "sal" (un valor al azar) distinta, así que la misma contraseña
    da hashes distintos: dos usuarios con la misma contraseña no se delatan entre sí.
    """
    return _hasheador.hash(contrasena)


def verificar_contrasena(hash_guardado: str, contrasena: str) -> bool:
    """Dice si la contraseña coincide con el hash guardado.

    Devuelve False si no coincide o si el hash está dañado: nunca lanza un error,
    para que quien la usa no tenga que distinguir casos (y no se filtren detalles).
    """
    try:
        return _hasheador.verify(hash_guardado, contrasena)
    except (VerificationError, InvalidHashError):
        return False
