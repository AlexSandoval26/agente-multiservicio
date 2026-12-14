import json

import pytest

from carga.lotes import publicar
from shared.base import conexion


def test_publicacion(entrega, entorno):
    db, _ = entorno
    args = entrega()
    lote = publicar(db, *args)
    assert publicar(db, *args) == lote
    with conexion(db) as cx:
        rows = cx.execute("SELECT actual,producto FROM scores WHERE cliente='cliente-demo' ORDER BY actual")
        assert [tuple(row) for row in rows] == [("01", "TARJETA"), ("02", "TARJETA"), ("03", None), ("04", None)]
    febrero = entrega("2024-02")
    meta = febrero[1] / "delivery.json"
    contenido = json.loads(meta.read_text())
    meta.write_text(json.dumps(dict(contenido, positive=0)))
    with pytest.raises(ValueError, match="conciliación"):
        publicar(db, *febrero)
    (febrero[1] / "resultado_prueba.csv").write_text("alterado")
    with pytest.raises(ValueError, match="manifiesto"):
        publicar(db, *febrero)
    with conexion(db) as cx:
        assert cx.execute("SELECT count(*) FROM lotes").fetchone()[0] == 1
        assert cx.execute("SELECT count(*) FROM scores").fetchone()[0] == 5
