import asyncio
import json

import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from app import crear_app
from carga.lotes import publicar
from consultas.registro import historial
from shared.base import conexion


def test_http_mcp_e_historial(entrega, entorno, caplog):
    asyncio.run(asyncio.wait_for(recorrido(entrega, entorno), timeout=20))
    assert all(text not in caplog.text for text in ("cliente-demo", "secreto-sintetico", "/privada/"))


async def recorrido(entrega, entorno):
    db, log = entorno
    api = crear_app()
    base = "/clientes/cliente-demo/obligaciones"
    async with api.router.lifespan_context(api), httpx.AsyncClient(
        transport=httpx.ASGITransport(app=api), base_url="http://localhost"
    ) as client:
        sin_lote = await client.get(base)
        assert sin_lote.status_code == 503 and sin_lote.json()["codigo"] == "sin_lote_publicado"
        publicar(db, *entrega())
        assert (await client.get("/clientes/otro-demo/obligaciones")).status_code == 200
        lista = (await client.get(base)).json()
        assert len(lista["obligaciones"]) == 4
        assert lista["obligaciones"][0]["periodo_producto"] == "2023-12"
        assert lista["obligaciones"][2]["periodo_producto"] is None
        ref = lista["obligaciones"][1]["obligacion_id"]
        assert lista["obligaciones"][1]["numero"] == "02"
        ruta_score = f"/obligaciones/{ref}/propension"
        score = (await client.get(ruta_score)).json()
        assert (score["score"], score["clase"], score["version"]) == (0.777, 1, "1")
        ajena = await client.get("/obligaciones/inexistente/propension")
        assert ajena.status_code == 404
        llamadas = []
        async with streamable_http_client("http://localhost/mcp", http_client=client) as (reader, writer, _):
            async with ClientSession(reader, writer) as sesion:
                await sesion.initialize()
                with conexion(db) as cx:
                    cx.execute("INSERT INTO scores(lote,cliente,original,actual,score,clase) "
                               "VALUES (1,'otro-demo','segunda','02',0.2,0)")
                assert {t.name for t in (await sesion.list_tools()).tools} == {
                    "listar_obligaciones", "consultar_propension",
                    "consultar_propension_por_numero_actual", "consultar_propension_por_numero_original",
                    "consultar_contexto_cobranza", "consultar_elegibilidad"}
                for herramienta, args, codigo in [
                    ("listar_obligaciones", {"cliente": "cliente-demo"}, 200),
                    ("listar_obligaciones", {"cliente": "otro-demo"}, 200),
                    ("consultar_propension", {"obligacion_id": ref}, 200),
                    ("consultar_propension", {"obligacion_id": "inexistente"}, 404),
                ]:
                    result = await sesion.call_tool(herramienta, args)
                    assert result.isError == (codigo >= 400), result.content
                    texto = result.content[0].text
                    body = json.loads(texto[texto.index("{"):])
                    llamadas.append((body, codigo))
                for campo, numero, codigo in [
                    ("actual", "01", 200), ("actual", "1", 404), ("actual", "02", 409),
                    ("original", "segunda", 200), ("original", "01", 404), ("original", "origen", 409),
                ]:
                    http = await client.get(f"/obligaciones/por-numero-{campo}/{numero}/propension")
                    mcp = await sesion.call_tool(f"consultar_propension_por_numero_{campo}", {"numero": numero})
                    assert http.status_code == codigo and mcp.isError == (codigo >= 400)
                    texto = mcp.content[0].text
                    respuesta = json.loads(texto[texto.index("{"):])
                    llamadas.append((respuesta, codigo))
                    esperado = http.json()
                    assert historial(db, log, {"id": esperado["consulta"]})[0]["respuesta"] == esperado
                    assert dict(respuesta, consulta=None) == dict(esperado, consulta=None)
                    if codigo == 409:
                        candidatas = respuesta["candidatas"]
                        assert respuesta["codigo"] == "obligacion_ambigua" and "score" not in respuesta
                        assert len(candidatas) == (2 if campo == "actual" else 4)
                        assert len({c["obligacion_id"] for c in candidatas}) == len(candidatas)
                        assert all(c[campo] == numero for c in candidatas)
                    elif codigo == 200:
                        assert respuesta["score"] == (0.777 if campo == "actual" else 0.2)
                    else:
                        assert respuesta["codigo"] == "sin_score_para_el_periodo"
        publicar(db, *entrega("2024-02", ()))
        vacia = (await client.get(base)).json()
        assert vacia["obligaciones"] == [] and vacia["periodo"] == "2024-02"
        anterior = await client.get(ruta_score)
        assert anterior.status_code == 404 and anterior.json()["periodo"] == "2024-02"
        with_db = historial(db, log, {})
        assert len(with_db) == 23
        for body, codigo in llamadas:
            item, = historial(db, log, {"id": body["consulta"]})
            assert item["interfaz"] == "mcp" and item["codigo_http"] == codigo
            assert item["respuesta"] == body
        assert historial(db, log, {"id": lista["consulta"]})[0]["respuesta"] == lista
        assert historial(db, log, {"id": score["consulta"]})[0]["respuesta"] == score
        assert len(historial(db, log, {"estado": "404", "operacion": "consultar_propension"})) == 2
        db.rename(db.with_suffix(".offline"))
        db.mkdir()
        fallo = await client.get(base)
        assert fallo.status_code == 503 and fallo.json()["codigo"] == "almacenamiento_indisponible"
        assert historial(db, log, {"id": fallo.json()["consulta"]})[0]["respuesta"] == fallo.json()
        assert "cliente-demo" not in log.read_text()


def test_numero_repetido_e_historial_anterior(entrega, entorno):
    from consultas.servicio import consultar
    from shared.base import conexion, preparar

    db, log = entorno
    lote = publicar(db, *entrega())
    with conexion(db) as cx:
        cx.execute("INSERT INTO scores(lote,cliente,original,actual,producto,score,clase) "
                   "VALUES (?, 'cliente-demo','origen-2','02','TARJETA',0.21,0)", (lote,))
        fila = cx.execute("SELECT id FROM scores WHERE original='origen' AND actual='02'").fetchone()[0]
        cx.execute("ALTER TABLE consultas DROP COLUMN formato")
        cx.execute("INSERT INTO consultas VALUES ('historica','2024-01-01','http','listar_obligaciones',"
                   "'{}','200',200,'listado',?,?)", (lote, json.dumps([fila])))
    clave = preparar(db)
    assert clave == preparar(db)
    antigua = historial(db, log, {"id": "historica"})[0]["respuesta"]
    assert antigua["obligaciones"] == [dict(original="origen", actual="02", producto="TARJETA",
                                            periodo_producto="2023-12")]
    _, body = consultar(db, log, clave, "http", cliente="cliente-demo")
    ids = [r["obligacion_id"] for r in body["obligaciones"] if r["numero"] == "02"]
    assert len(set(ids)) == 2
    assert [consultar(db, log, clave, "http", obligacion_id=i)[1]["score"] for i in ids] == [0.777, 0.21]
