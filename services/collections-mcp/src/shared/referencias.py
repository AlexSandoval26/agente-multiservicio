"""Identificador público estable de una obligación, independiente del lote."""
from base64 import urlsafe_b64decode, urlsafe_b64encode
from binascii import Error


def identificar(cliente, original, actual):
    # El importador valida que ninguna parte esté vacía o contenga '#'.
    clave = "#".join((cliente, original, actual)).encode()
    return urlsafe_b64encode(clave).decode().rstrip("=")


def descomponer(referencia):
    try:
        datos = urlsafe_b64decode(referencia + "=" * (-len(referencia) % 4))
        partes = datos.decode().split("#")
    except (ValueError, Error):
        return None
    if len(partes) == 3 and all(partes) and identificar(*partes) == referencia:
        return partes
    return None
