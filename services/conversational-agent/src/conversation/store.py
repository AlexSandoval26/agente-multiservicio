"""Estado y evidencia de los turnos de la demo local."""

import json
import sqlite3
from contextlib import closing
from uuid import uuid4


class TurnConflict(Exception):
    pass


class Conversations:
    def __init__(self, path, accounts, flow):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.accounts = accounts
        self.flow = flow
        with closing(self.connect()) as db, db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY, customer TEXT NOT NULL,
                    choices TEXT NOT NULL, selected TEXT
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

    def start(self):
        identifier = uuid4().hex
        with closing(self.connect()) as db, db:
            db.execute("INSERT INTO sessions VALUES (?, ?, '[]', NULL)", (identifier, self.accounts.customer))
        return identifier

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
            position = db.execute("SELECT COUNT(*) FROM turns WHERE session_id=?", (session,)).fetchone()[0] + 1
            customer, choices, selected = current
            state = self.flow.invoke({
                "conversation": session, "execution": uuid4().hex, "turn": position,
                "customer": customer, "message": message, "choices": json.loads(choices),
                "selected": selected, "events": [],
            })
            result = {
                "conversacion": session, "turno": position, "respuesta": state["response"],
                "estado": state["status"], "modelo": state.get("model", {}),
            }
            if "decision" in state:
                result["decision"] = state["decision"]
            if state["status"] == "saldo_informado":
                result["saldo"] = state["balance"]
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
