"""Almacén local. Los lotes y sus filas se conservan para reconstruir consultas."""
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
LOCAL = ROOT / "reports/007-consultas"


def ruta_base():
    return Path(os.getenv("COBRANZA_DB", LOCAL / "consultas.sqlite3"))


def ruta_fallos():
    return Path(os.getenv("COBRANZA_LOG", LOCAL / "fallos.jsonl"))


@contextmanager
def conexion(path):
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys=ON")
        with db:
            yield db
    finally:
        db.close()


def preparar(path):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.close(os.open(path, os.O_CREAT | os.O_RDWR, 0o600))
    with conexion(path) as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS lotes (
                id INTEGER PRIMARY KEY, periodo TEXT NOT NULL, version TEXT NOT NULL,
                huella TEXT NOT NULL UNIQUE, mes_producto TEXT NOT NULL,
                publicado TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS scores (
                id INTEGER PRIMARY KEY, lote INTEGER NOT NULL REFERENCES lotes,
                cliente TEXT NOT NULL, original TEXT NOT NULL, actual TEXT NOT NULL,
                producto TEXT, score REAL NOT NULL, clase INTEGER NOT NULL,
                UNIQUE(lote, cliente, original, actual)
            );
            CREATE INDEX IF NOT EXISTS scores_actual ON scores(lote, actual);
            CREATE INDEX IF NOT EXISTS scores_original ON scores(lote, original);
            CREATE TABLE IF NOT EXISTS contextos (
                id INTEGER PRIMARY KEY, lote INTEGER NOT NULL REFERENCES lotes,
                huella TEXT NOT NULL, sintetico INTEGER NOT NULL, UNIQUE(lote,huella)
            );
            CREATE TABLE IF NOT EXISTS contexto_filas (
                contexto INTEGER NOT NULL REFERENCES contextos, score INTEGER NOT NULL REFERENCES scores,
                payload TEXT NOT NULL, PRIMARY KEY(contexto,score)
            );
            CREATE TABLE IF NOT EXISTS consultas (
                id TEXT PRIMARY KEY, fecha TEXT NOT NULL, interfaz TEXT NOT NULL,
                operacion TEXT NOT NULL, parametros TEXT NOT NULL, estado TEXT NOT NULL,
                codigo_http INTEGER NOT NULL, resultado TEXT NOT NULL,
                lote INTEGER REFERENCES lotes, filas TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS respuestas_contexto (
                consulta TEXT PRIMARY KEY REFERENCES consultas, payload TEXT NOT NULL
            );
        """)
        db.execute("BEGIN IMMEDIATE")
        if "formato" not in {r["name"] for r in db.execute("PRAGMA table_info(consultas)")}:
            db.execute("ALTER TABLE consultas ADD COLUMN formato INTEGER NOT NULL DEFAULT 1")
        db.execute("CREATE TABLE IF NOT EXISTS auditoria (id INTEGER PRIMARY KEY CHECK(id=1), clave BLOB NOT NULL)")
        db.execute("INSERT OR IGNORE INTO auditoria VALUES (1,randomblob(32))")
        return db.execute("SELECT clave FROM auditoria WHERE id=1").fetchone()[0]
