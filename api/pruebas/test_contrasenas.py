"""Pruebas del hash de contraseñas."""

from amorfi.servicios.contrasenas import hashear_contrasena, verificar_contrasena

CONTRASENA = "una contraseña de prueba"


def test_el_hash_no_contiene_la_contrasena() -> None:
    hash_calculado = hashear_contrasena(CONTRASENA)

    assert CONTRASENA not in hash_calculado
    assert hash_calculado.startswith("$argon2id$")


def test_la_misma_contrasena_da_hashes_distintos() -> None:
    # Por la sal: cada hash lleva un valor al azar distinto.
    assert hashear_contrasena(CONTRASENA) != hashear_contrasena(CONTRASENA)


def test_la_contrasena_correcta_se_acepta() -> None:
    hash_calculado = hashear_contrasena(CONTRASENA)

    assert verificar_contrasena(hash_calculado, CONTRASENA) is True


def test_una_contrasena_incorrecta_se_rechaza() -> None:
    hash_calculado = hashear_contrasena(CONTRASENA)

    assert verificar_contrasena(hash_calculado, "otra contraseña") is False


def test_un_hash_danado_se_rechaza_sin_error() -> None:
    assert verificar_contrasena("esto no es un hash", CONTRASENA) is False
