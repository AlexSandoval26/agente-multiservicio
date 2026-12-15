import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import httpx

from adapters.synthetic import evaluation_case
from app import create_app, create_store
from models.intent import Intent, ModelFailure, openrouter
from evaluation.runner import evaluate


def simulated_model(message, choices, selected, *, history=(), mode=None):
    positions = {"La primera.": 1, "Ahora la segunda.": 2, "La tercera.": 3}
    if message == "Falla":
        raise ModelFailure("json_invalido", {"json_valido": False})
    position = positions.get(message)
    return Intent(accion="seleccionar" if position else "consultar_saldo", posicion=position), {"json_valido": True}


class ModelConfigurationTests(unittest.TestCase):
    def test_live_prompt_uses_redaction_and_dialogue_state(self):
        client = SimpleNamespace(completion=Mock(return_value=SimpleNamespace(
            model="control", usage=None, choices=[SimpleNamespace(
                message=SimpleNamespace(content='{"accion":"aceptar_traslado","posicion":null}'),
            )],
        )))
        with patch("models.intent.load_dotenv"), patch.dict("sys.modules", {"litellm": client}), patch.dict(
            "os.environ", {"OPENROUTER_API_KEY": "clave_de_control"}
        ):
            model = openrouter(redact=True)
            model("Si transladame mi correo es prueba@example.com, mi saldo es 9.876.543 y mi ID 123456",
                  ["identificador_interno"], None, mode="sondeo_con_autorizacion",
                  history=[{"estado": "espera_autorizacion", "respuesta": "saldo de prueba 80000"}])
            context = client.completion.call_args.kwargs["messages"][-1]["content"]
            for private in ("prueba@example.com", "9.876.543", "123456", "80000", "identificador_interno"):
                self.assertNotIn(private, context)
            self.assertIn("Si transladame", context)
            self.assertIn("espera_autorizacion", context)
            model("Obligación 2", ["ref_1", "ref_2"], None)
            self.assertIn("posición 2", client.completion.call_args.kwargs["messages"][-1]["content"])

    def test_yaml_defaults_and_reasoning_belong_to_configured_model(self):
        result = SimpleNamespace(model="modelo_informado", usage=None, choices=[SimpleNamespace(
            message=SimpleNamespace(content='{"accion":"consultar_saldo","posicion":null}'),
        )])
        client = SimpleNamespace(completion=Mock(return_value=result))
        with patch("models.intent.load_dotenv"), patch.dict("sys.modules", {"litellm": client}), patch.dict(
            "os.environ", {"OPENROUTER_API_KEY": "clave_de_control"}, clear=True,
        ):
            openrouter()("¿Mi saldo?", [], None)
            request = client.completion.call_args.kwargs
            self.assertEqual(request["model"], "openrouter/nvidia/nemotron-3.5-super-vl:free")
            self.assertEqual(request["extra_body"], {"reasoning": {"enabled": False}})
            openrouter("openrouter/otro:free")("¿Mi saldo?", [], None)
            self.assertNotIn("extra_body", client.completion.call_args.kwargs)

    def test_override_is_forwarded_and_secret_is_absent_from_metadata(self):
        result = SimpleNamespace(model="modelo_informado", usage=None, choices=[SimpleNamespace(
            message=SimpleNamespace(content='{"accion":"seleccionar","posicion":2}'),
        )])
        client = SimpleNamespace(completion=Mock(return_value=result))
        with patch("models.intent.load_dotenv"), patch.dict("sys.modules", {"litellm": client}), patch.dict(
            "os.environ", {"AGENT_LLM_MODEL": "openrouter/default", "OPENROUTER_API_KEY": "clave_de_control"}
        ):
            default = openrouter()
            _, default_metadata = default("La segunda", ["a", "b"], None)
            override = openrouter("openrouter/alternativo:free", reasoning_override="off")
            intent, metadata = override("La segunda", ["a", "b"], "a",
                                        history=[{"mensaje": "¿Cuánto debo?", "respuesta": "¿Cuál tarjeta?"}])
        self.assertEqual(default_metadata["modelo_solicitado"], "openrouter/default")
        self.assertEqual(client.completion.call_args.kwargs["model"], "openrouter/alternativo:free")
        self.assertEqual(client.completion.call_args.kwargs["extra_body"], {"reasoning": {"enabled": False}})
        context = client.completion.call_args.kwargs["messages"][-1]["content"]
        self.assertIn("¿Cuál tarjeta?", context)
        self.assertNotIn('"a"', context)
        self.assertEqual(intent.posicion, 2)
        self.assertEqual(metadata["modelo_informado"], "modelo_informado")
        self.assertNotIn("clave_de_control", repr(metadata))


class ConversationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        folder = self.enterContext(tempfile.TemporaryDirectory())
        self.store = create_store(Path(folder) / "test.sqlite", simulated_model)
        asgi = create_app(self.store)
        self.client = await self.enterAsyncContext(httpx.AsyncClient(
            transport=httpx.ASGITransport(app=asgi), base_url="http://agent.local",
        ))

    async def test_dataset_three_turns(self):
        case = evaluation_case("E05_cambio_obligacion")
        report = evaluate(self.store, case)
        self.assertTrue(report["cumple"], report)
        self.assertEqual([turn["resultado"]["saldo"]["importe"] for turn in report["turnos"][1:]],
                         [120000, 90000])

    async def test_api_isolates_sessions_and_replays_turn(self):
        first, second = [(await self.client.post("/conversaciones")).json()["conversacion"] for _ in range(2)]
        path = f"/conversaciones/{first}/turnos"
        clarify = await self.client.post(path, json={"id": "a", "mensaje": "¿Mi saldo?"})
        self.assertEqual(clarify.json()["estado"], "espera_obligacion")
        message = {"id": "b", "mensaje": "Ahora la segunda."}
        response = await self.client.post(path, json=message)
        self.assertEqual(response.json()["saldo"]["obligacion"], "ob_b")
        self.assertEqual((await self.client.post(path, json=message)).json(), response.json())
        self.assertEqual(len(self.store.events(first, "b")), 7)
        self.assertEqual((await self.client.post(path, json={**message, "mensaje": "La primera."})).status_code, 409)
        other = await self.client.post(f"/conversaciones/{second}/turnos", json={"id": "a", "mensaje": "¿Mi saldo?"})
        self.assertEqual(other.json()["estado"], "espera_obligacion")
        self.assertEqual(other.json()["turno"], 1)

    async def test_invalid_selection_and_model_failure(self):
        session = self.store.start()
        self.store.turn(session, "a", "¿Mi saldo?")
        result = self.store.turn(session, "b", "La tercera.")
        self.assertEqual(result["estado"], "espera_obligacion")
        self.assertNotIn("saldo", result)
        self.assertFalse(any(event["etapa"] == "contexto" for event in self.store.events(session, "b")))
        failure = self.store.turn(session, "c", "Falla")
        self.assertEqual(failure["estado"], "modelo_no_disponible")
        event = next(event for event in self.store.events(session, "c") if event["etapa"] == "orientar")
        self.assertEqual(event["motivo"], "json_invalido")
        self.assertEqual(self.store.turn(session, "d", "La primera.")["saldo"]["importe"], 120000)

    async def test_demo_callbacks_create_independent_sessions(self):
        asgi = create_app(self.store, demo=True)
        async with asgi.router.lifespan_context(asgi), httpx.AsyncClient(
            transport=httpx.ASGITransport(app=asgi), base_url="http://agent.local",
        ) as client:
            config = await client.get("/demo/config")
            self.assertEqual(config.status_code, 200)
            names = {dependency["api_name"] for dependency in config.json()["dependencies"]}
            self.assertTrue({"iniciar_sesion", "enviar"} <= names)
            for session_hash in ("primera-demo", "segunda-demo"):
                response = await client.post("/demo/gradio_api/run/iniciar_sesion",
                                             json={"data": ["Reactivo", self.store.accounts.customer], "session_hash": session_hash})
                self.assertEqual(response.status_code, 200, response.text)
                self.assertEqual(response.json()["data"][1], [])
            first = await client.post("/demo/gradio_api/run/enviar", json={
                "data": ["Ahora la segunda.", [], None], "session_hash": "primera-demo",
            })
            second = await client.post("/demo/gradio_api/run/enviar", json={
                "data": ["¿Mi saldo?", [], None], "session_hash": "segunda-demo",
            })
            self.assertIn("90000 COP", first.text)
            self.assertIn("tarjeta 1 o tarjeta 2", second.text)
