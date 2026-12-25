"""Tipos que usan varios esquemas."""

from typing import Annotated

from pydantic import Field, StringConstraints

# Texto al que se le sacan los espacios de los bordes antes de validarlo.
# A las contraseñas NO: los espacios son parte de ellas.
type TextoSinEspaciosEnLosBordes = Annotated[str, StringConstraints(strip_whitespace=True)]

# Un precio en pesos enteros. strict=True: tiene que llegar como número entero
# (no se acepta "8000" como texto, ni 8000.5, ni true).
# El tope evita errores de tipeo como un cero de más... o de diez.
type Precio = Annotated[int, Field(strict=True, gt=0, le=10_000_000)]

# Un monto en pesos que puede ser cero (pagos, descuentos). Mismas reglas que Precio.
type Monto = Annotated[int, Field(strict=True, ge=0, le=10_000_000)]

# Cuántas unidades de un ítem. El tope ataja errores de tipeo.
type Cantidad = Annotated[int, Field(strict=True, gt=0, le=1000)]

# El id de algo guardado en la base.
type Identificador = Annotated[int, Field(strict=True, gt=0)]
