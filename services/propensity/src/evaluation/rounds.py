"""Comparación exploratoria v1 sobre una única selección externa."""

import re
from uuid import uuid4

import pandas as pd
from plotly.subplots import make_subplots
from sklearn.calibration import calibration_curve
from sklearn.metrics import roc_curve

from contracts.recipe import load
from evaluation.gaps import dashboard, gaps
from shared.provenance import SERVICE, code_hashes

RECIPES = ("constant", "logistic", "logistic-woe-classic", "logistic-woe",
           "xgboost", "lightgbm", "catboost", "random-forest")


class Round:
    paths = [SERVICE / "recipes" / f"{name}.toml" for name in RECIPES]

    def __init__(self, tracker):
        self.tracker = tracker
        self.id = "exploracion-v1-" + uuid4().hex
        self.profile = load(SERVICE / "population.toml")
        if self.profile["cross_validation"]["strategy"] != "none":
            raise ValueError("La ronda requiere validación externa.")
        self.runs = []
        self.figure = make_subplots(rows=1, cols=2, subplot_titles=("ROC", "Calibración"))
        for col, x, y in [(1, "Tasa de falsos positivos", "Sensibilidad"),
                          (2, "Probabilidad media", "Fracción de positivos")]:
            self.figure.update_xaxes(title_text=x, row=1, col=col)
            self.figure.update_yaxes(title_text=y, row=1, col=col)
            self.figure.add_shape(type="line", x0=0, x1=1, y0=0, y1=1,
                                  line=dict(dash="dot", color="gray"), row=1, col=col)

    def start(self, run, path):
        code = f"EXP-{self.paths.index(path):03d}"
        self.runs.append(run)
        self.tracker.client.set_tag(run, "round", self.id)
        self.tracker.client.set_tag(run, "experiment_code", code)

    def curves(self, run, y, scores):
        fpr, tpr, _ = roc_curve(y, scores)
        observed, predicted = calibration_curve(y, scores, n_bins=10, strategy="quantile")
        name = self.tracker.client.get_run(run).data.params["recipe"]
        for col, x, z, mode in [(1, fpr, tpr, "lines"), (2, predicted, observed, "lines+markers")]:
            self.figure.add_scatter(x=x, y=z, name=name, legendgroup=name, showlegend=col == 1,
                                    mode=mode, row=1, col=col)

    def finish(self):
        client = self.tracker.client
        records = [client.get_run(run) for run in self.runs]
        table = comparison(records)
        table["delta_constant"] = table.f1 - table.f1.iloc[0]
        csv = table.to_csv(index=False)
        html = self.figure.to_html(include_plotlyjs=True)
        for row, record in zip(table.itertuples(), records):
            if row.run != self.runs[0]:
                self.tracker.compare(row.run, self.runs[0])
            review = (f"F1 de validación {row.f1:.5f} con corte {row.threshold:.5f} "
                      f"y {row.f1_half:.5f} a 0,5. Diferencia frente a la constante "
                      f"{row.delta_constant:+.5f}. Brecha entrenamiento menos validación "
                      f"{row.f1_gap:+.5f}. ROC-AUC {row.roc_auc:.5f}. Brier {row.brier:.5f}.")
            if row.run == self.runs[0]:
                decision = "Referencia positiva."
            elif row.delta_constant <= 0:
                decision = "Sin mejora de F1 frente a la constante."
            elif row.f1 == table.f1.max():
                decision = "Mayor F1 observado. Priorizar su verificación."
            else:
                decision = "Supera la constante, por debajo del máximo observado."
            note = record.data.tags["mlflow.note.content"].replace("Decisión pendiente.", decision)
            client.set_tag(row.run, "mlflow.note.content", note + "\n\n" + review +
                           "\n\nExploratorio. Umbral elegido en validación. Disponibilidad y maduración por confirmar.")
            client.log_metric(row.run, "delta_constant", row.delta_constant)
            client.log_text(row.run, csv, "comparison.csv")
            client.log_text(row.run, html, "curves.html")
        publish_gaps(self.tracker, records, table)


def comparison(records):
    keys = ("version", "protocol", "train_hash", "evaluation_hash", "predictors")
    if (len(records) != len(RECIPES)
            or any(r.info.status != "FINISHED" or r.data.tags.get("stage") != "validation"
                   for r in records)
            or any(len({r.data.params[k] for r in records}) != 1 for k in keys)):
        raise ValueError("Ronda incompleta o poblaciones incompatibles.")
    rows = []
    for i, record in enumerate(records):
        data = record.data
        if (data.tags["experiment_code"] != f"EXP-{i:03d}"
                or data.params["recipe"] != RECIPES[i] + ":v1"):
            raise ValueError("La ronda no corresponde a las recetas de exploración v1.")
        metrics = data.metrics
        rows.append(dict(code=data.tags["experiment_code"], recipe=data.params["recipe"],
                         run=record.info.run_id, **(metrics | gaps(metrics))))
    return pd.DataFrame(rows)


def publish_gaps(tracker, records, table):
    client = tracker.client
    columns = ["code", "recipe", "run", "threshold", "train_f1", "f1", "f1_gap",
               "train_f1_half", "f1_half", "f1_gap_half", "f1_gap_relative",
               "roc_auc_gap", "average_precision_gap", "brier_gap"]
    csv = table.reindex(columns=columns).to_csv(index=False)
    html = dashboard(table)
    for record in records:
        run = record.info.run_id
        for name, value in gaps(record.data.metrics).items():
            if name not in record.data.metrics:
                client.log_metric(run, name, value)
        existing = {item.path for item in client.list_artifacts(run, "gaps")}
        for path, content in [("gaps/comparison.csv", csv), ("gaps/dashboard.html", html)]:
            if path not in existing:
                client.log_text(run, content, path)
        if "gaps/code.json" not in existing:
            client.log_dict(run, code_hashes("evaluation/gaps.py", "evaluation/rounds.py"),
                            "gaps/code.json")


def enrich(tracker, round_id):
    if not re.fullmatch(r"exploracion-v1-[0-9a-f]{32}", round_id):
        raise ValueError("Identificador de ronda inválido.")
    records = tracker.client.search_runs([tracker.experiment], f"tags.round = '{round_id}'")
    records = sorted(records, key=lambda r: r.data.tags["experiment_code"])
    table = comparison(records)
    publish_gaps(tracker, records, table)
    return dict(round=round_id, runs=len(records))
