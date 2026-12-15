"""Estado y evidencia de los turnos de la demo local."""

import json
import os
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from uuid import uuid4

from adapters.mcp_accounts import ContextUnavailable
from conversation.proactive import assess_opening
from conversation.wording import compose_response


class TurnConflict(Exception):
    pass


class Conversations:
    def __init__(self, path, accounts, flow, *, compose=None):
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        os.close(os.open(path, os.O_CREAT | os.O_RDWR, 0o600))
        self.path = path
        self.accounts = accounts
        self.flow = flow
        self.compose = compose
        with closing(self.connect()) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY, customer TEXT NOT NULL,
                    choices TEXT NOT NULL, selected TEXT
                );
                CREATE TABLE IF NOT EXISTS openings (
                    id TEXT PRIMARY KEY, session_id TEXT UNIQUE NOT NULL REFERENCES sessions(id),
                    result TEXT NOT NULL, active INTEGER NOT NULL
                );
                CREATE TABLE IF NOT EXISTS reviews (id TEXT PRIMARY KEY, result TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS handoffs (
                    id TEXT PRIMARY KEY, session_id TEXT UNIQUE NOT NULL REFERENCES sessions(id),
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS turns (
                    session_id TEXT NOT NULL REFERENCES sessions(id),
                    request_id TEXT NOT NULL, position INTEGER NOT NULL,
                    message TEXT NOT NULL, result TEXT NOT NULL,
                    PRIMARY KEY (session_id, request_id),
                    UNIQUE (session_id, position)
                );
                CREATE TABLE IF NOT EXISTS events (
                    session_id TEXT NOT NULL, request_id TEXT NOT NULL,
                    position INTEGER NOT NULL, event TEXT NOT NULL,
                    PRIMARY KEY (session_id, request_id, position),
                    FOREIGN KEY (session_id, request_id) REFERENCES turns(session_id, request_id)
                );
            """)

    def connect(self):
        db = sqlite3.connect(self.path, timeout=20)
        db.execute("PRAGMA foreign_keys = ON")
        return db

    def start(self, customer=None):
        customer = customer or self.accounts.customer
        identifier = uuid4().hex
        with closing(self.connect()) as db, db:
            db.execute("INSERT INTO sessions VALUES (?, ?, '[]', NULL)", (identifier, customer))
        return identifier

    def assess(self, customer, threshold):
        result = assess_opening(self.accounts, customer, threshold)
        if result["motivo"] == "contexto_indisponible":
            raise ContextUnavailable()
        if result["motivo"] == "sin_obligaciones":
            raise KeyError(customer)
        return result

    def open_proactive(self, opening_id, threshold, customer=None):
        customer = customer or self.accounts.customer
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute(
                "SELECT o.result, s.customer FROM openings o JOIN sessions s ON s.id=o.session_id WHERE o.id=?",
                (opening_id,),
            ).fetchone()
            if existing:
                if existing[1] != customer:
                    raise TurnConflict("La apertura corresponde a otro cliente.")
                return self.public_opening(json.loads(existing[0]))
            session = uuid4().hex
            result = self.assess(customer, threshold)
            compose_response(result, self.compose)
            result.update(conversacion=session, apertura=opening_id)
            choices = [item["obligacion_id"] for item in result["obligaciones"]]
            db.execute("INSERT INTO sessions VALUES (?,?,?,?)",
                       (session, customer, json.dumps(choices), result.get("seleccion")))
            db.execute("INSERT INTO openings VALUES (?,?,?,?)",
                       (opening_id, session, json.dumps(result, ensure_ascii=False), result["estado"] == "sondeo_abierto"))
        return self.public_opening(result)

    def review_proactive(self, review_id, threshold, customer=None):
        customer = customer or self.accounts.customer
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            previous = db.execute("SELECT result FROM reviews WHERE id=?", (review_id,)).fetchone()
            if previous:
                saved = json.loads(previous[0])
                if saved.get("cliente", self.accounts.customer) != customer:
                    raise TurnConflict("La revisión corresponde a otro cliente.")
                return saved
            candidate = self.public_opening(self.assess(customer, threshold))
            result = {**candidate, "revision": review_id, "cliente": customer}
            if result["estado"] == "sondeo_abierto":
                result.update(estado="sondeo_recomendado", mensaje_propuesto=result.pop("respuesta"))
            db.execute("INSERT INTO reviews VALUES (?,?)", (review_id, json.dumps(result, ensure_ascii=False)))
            return result

    @staticmethod
    def public_opening(result):
        return {key: value for key, value in result.items() if key != "contexto_gestor"}

    @staticmethod
    def deliver_handoff(db, session, payload):
        receipt = uuid4().hex
        db.execute("INSERT INTO handoffs VALUES (?,?,?)", (receipt, session, json.dumps(payload, ensure_ascii=False)))
        return receipt

    def turn(self, session, request_id, message):
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            current = db.execute("SELECT customer, choices, selected FROM sessions WHERE id=?", (session,)).fetchone()
            if current is None:
                raise KeyError(session)
            existing = db.execute(
                "SELECT message, result FROM turns WHERE session_id=? AND request_id=?", (session, request_id)
            ).fetchone()
            if existing:
                if existing[0] != message:
                    raise TurnConflict("El identificador ya corresponde a otro mensaje.")
                return json.loads(existing[1])
            opening = db.execute("SELECT result,active FROM openings WHERE session_id=?", (session,)).fetchone()
            if opening and opening[1] == -1:
                raise TurnConflict("La gestión proactiva está cerrada.")
            position = db.execute("SELECT COUNT(*) FROM turns WHERE session_id=?", (session,)).fetchone()[0] + 1
            customer, choices, selected = current
            recent = db.execute("SELECT message,result FROM turns WHERE session_id=? ORDER BY position DESC LIMIT 4",
                                (session,)).fetchall()
            history = []
            for prior_message, prior_result in reversed(recent):
                prior = json.loads(prior_result)
                history.append({"mensaje": prior_message, "respuesta": prior["respuesta"], "estado": prior["estado"]})
            last_status = next((turn["estado"] for turn in reversed(history)
                                if turn["estado"] != "modelo_no_disponible"), None)
            consent_requested = position == 1 or last_status in {
                "espera_autorizacion", "espera_aclaracion_sondeo", "solicitud_fuera_de_alcance",
                "transferencia_indisponible",
            }
            if opening and opening[1] and len(history) < 4:
                initial = json.loads(opening[0])["respuesta"]
                history.insert(0, {"respuesta": initial, "estado": "solicitud_autorizacion_traslado"})
            state = self.flow.invoke({
                "conversation": session, "execution": uuid4().hex, "turn": position,
                "customer": customer, "message": message, "choices": json.loads(choices),
                "selected": selected, "events": [],
                "mode": "sondeo" if opening and opening[1] else "saldo",
                "consent_requested": consent_requested,
                "history": history,
            })
            result = {
                "conversacion": session, "turno": position, "respuesta": state["response"],
                "estado": state["status"], "modelo": state.get("model", {}),
            }
            if opening and opening[1] and state["status"] in {"traslado_pendiente", "sondeo_rechazado"}:
                action = "registrar_rechazo"
                evidence = f"turno:{request_id}"
                closed = True
                if state["status"] == "traslado_pendiente":
                    history = [dict(mensaje=row[0], respuesta=json.loads(row[1])["respuesta"]) for row in db.execute(
                        "SELECT message,result FROM turns WHERE session_id=? ORDER BY position", (session,)
                    )]
                    payload = {"apertura": json.loads(opening[0]), "historial": history,
                               "autorizacion": message, "tipo": "gestor_simulado"}
                    action = "solicitar_transferencia"
                    receipt = self.deliver_handoff(db, session, payload)
                    if receipt:
                        evidence = receipt
                        result.update(estado="transferencia_recibida", comprobante=receipt,
                                      respuesta="El gestor de la demostración recibió tu solicitud para revisar opciones de pago. "
                                                "Aquí termina mi atención.")
                    else:
                        closed = False
                        result.update(estado="transferencia_indisponible",
                                      respuesta="No hemos podido trasladar el chat. Puedes intentarlo de nuevo.")
                state["events"].insert(-1, {
                    "conversacion": session, "ejecucion": state["execution"], "turno": position,
                    "etapa": "ejecutar", "intento": 1, "estado": "completada" if closed else "fallida",
                    "fecha": datetime.now(UTC).isoformat(), "accion": action, "evidencia": [evidence],
                })
                result["sesion_cerrada"] = closed
                if closed:
                    db.execute("UPDATE openings SET active=-1 WHERE session_id=?", (session,))
                    state["events"][-1].update(estado="completada", motivo="sesion_cerrada", evidencia=[evidence])
            if "decision" in state:
                result["decision"] = state["decision"]
            if state["status"] == "saldo_informado":
                result["saldo"] = state["balance"]
            if state["status"] != "modelo_no_disponible":
                compose_response(result, self.compose)
                if wording := result.get("redaccion"):
                    state["events"].insert(-1, {
                        "conversacion": session, "ejecucion": state["execution"], "turno": position,
                        "etapa": "redactar", "intento": 1, "fecha": datetime.now(UTC).isoformat(),
                        "estado": "fallida" if wording.get("motivo") else "completada",
                        "evidencia": [wording["plantilla"]], "motivo": wording.get("motivo", wording["origen"]),
                    })
            db.execute("INSERT INTO turns VALUES (?, ?, ?, ?, ?)",
                       (session, request_id, position, message, json.dumps(result, ensure_ascii=False)))
            db.executemany("INSERT INTO events VALUES (?, ?, ?, ?)", [
                (session, request_id, index, json.dumps(event, ensure_ascii=False))
                for index, event in enumerate(state["events"], 1)
            ])
            db.execute("UPDATE sessions SET choices=?, selected=? WHERE id=?",
                       (json.dumps(state["choices"]), state["selected"], session))
            return result

    def events(self, session, request_id):
        with closing(self.connect()) as db:
            rows = db.execute(
                "SELECT event FROM events WHERE session_id=? AND request_id=? ORDER BY position",
                (session, request_id),
            ).fetchall()
        return [json.loads(row[0]) for row in rows]
