"""Contraste de ventanas históricas con una población externa compartida."""

from uuid import uuid4

import pandas as pd

from contracts.recipe import load
from evaluation.rounds import Round, publish_gaps
from shared.provenance import SERVICE
from shared.schema import PERIOD
from validation.feature_stats import describe, divergence, intervals

CODES = (5, 8, 9, 10, 11, 12)
REVIEW = {"pago_relativo_1m", "cambio_pago_3m", "meses_pago_observado_3m"}
RECENT = ["cuota_1m", "pago_1m", "pago_relativo_1m", "cambio_cuota_1m"]
RECENCY = "meses_desde_pago_positivo_6m"


def history(window):
    return [f"{key}_{window}m" for key in ("meses_pago_observado", "pago_medio",
                                           "frecuencia_pago_positivo", "cuota_media")]


def reduced(six, three, combined):
    columns = history(6 if six >= three else 3) + [RECENCY]
    if combined > six:
        columns += ["pago_1m", "cambio_cuota_1m"]
    return columns


def monthly(population):
    """Comparar distribución y cobertura. Ninguna etiqueta interviene en los cortes."""
    train = population.train[0]
    rows = []
    for name in train:
        scheme = intervals(train[name])
        base = describe(train[name], scheme)["shares"]
        for role, (frame, _, keys) in [("train", population.train), ("validation", population.validation)]:
            for month, block in frame.groupby(keys[PERIOD]):
                summary = describe(block[name], scheme)
                rows.append(dict(role=role, month=month, feature=name,
                                 observed=summary["observed"] / len(block),
                                 js_bits=divergence(base, summary["shares"])["js"],
                                 history_any=block["meses_pago_observado_6m"].gt(0).mean(),
                                 complete_3m=block["meses_pago_observado_3m"].eq(3).mean(),
                                 complete_6m=block["meses_pago_observado_6m"].eq(6).mean()))
    return pd.DataFrame(rows)


class SelectionRound(Round):
    def __init__(self, tracker):
        super().__init__(tracker)
        self.id = "seleccion-v1-" + uuid4().hex
        self.columns = []

    def recipes(self, predictors):
        base = load(SERVICE / "recipes/lightgbm.toml")
        self.columns.append(predictors)
        yield base

        def variant(name, hypothesis, columns):
            self.columns.append(columns)
            return dict(base, recipe=f"lightgbm-{name}:v1", hypothesis=hypothesis,
                        reference=base["recipe"], branches={"base": dict(columns=columns,
                                                                         steps=["identity:v1"])})

        yield variant("revision", "Contrastar las once variables de la revisión estadística.",
                      [name for name in predictors if name not in REVIEW])
        for window in (6, 3):
            yield variant(f"historia-{window}m", f"Medir el aporte de una ventana de {window} meses.",
                          history(window))
        yield variant("combinada", "Añadir señales recientes y recencia a la historia de seis meses.",
                      history(6) + [RECENCY] + RECENT)
        scores = [self.tracker.client.get_run(run).data.metrics["f1"] for run in self.runs[2:]]
        yield variant("reducida", "Combinar la ventana seleccionada con recencia y evitar redundancias.",
                      reduced(*scores))

    def start(self, run, path):
        code = CODES[len(self.runs)]
        self.runs.append(run)
        self.tracker.client.set_tag(run, "round", self.id)
        self.tracker.client.set_tag(run, "experiment_code", f"EXP-{code:03d}")

    def finish_selection(self, population):
        client = self.tracker.client
        records = [client.get_run(run) for run in self.runs]
        keys = ("version", "train_hash", "evaluation_hash", "protocol", "model", "seed")
        if (len(records) != len(CODES) or any(r.info.status != "FINISHED" for r in records)
                or any(len({r.data.params[k] for r in records}) != 1 for k in keys)):
            raise ValueError("La selección requiere seis ejecuciones comparables.")
        stats = monthly(population)
        rows = []
        for record, columns in zip(records, self.columns, strict=True):
            data = record.data
            subset = stats[stats.feature.isin(columns)]
            valid = subset[subset.role == "validation"]
            measures = dict(max_monthly_js=float(subset.js_bits.max()),
                            mean_validation_js=float(valid.js_bits.mean()),
                            min_observed=float(valid.observed.min()),
                            complete_3m=float(valid.complete_3m.iloc[0]),
                            complete_6m=float(valid.complete_6m.iloc[0]),
                            delta_reference=data.metrics["f1"] - records[0].data.metrics["f1"])
            for key, value in measures.items():
                client.log_metric(record.info.run_id, key, value)
            client.log_text(record.info.run_id, subset.to_csv(index=False), "monthly.csv")
            rows.append(dict(code=data.tags["experiment_code"], run=record.info.run_id,
                             recipe=data.params["recipe"], predictors=len(columns),
                             columns="|".join(columns), **measures, **data.metrics))
        table = pd.DataFrame(rows)
        csv = table.to_csv(index=False)
        curves = self.figure.to_html(include_plotlyjs=True)
        for row, record in zip(table.itertuples(), records, strict=True):
            if row.run != self.runs[0]:
                self.tracker.compare(row.run, self.runs[0])
            review = (f"{row.predictors} predictores. F1 {row.f1:.6f}, diferencia frente a EXP-005 "
                      f"{row.delta_reference:+.6f}. Brecha {row.f1_gap:+.6f}. "
                      f"Divergencia media en noviembre {row.mean_validation_js:.6f} bits. "
                      "Comparación exploratoria con selección de umbral en noviembre.")
            note = record.data.tags["mlflow.note.content"].replace("Decisión pendiente.", review)
            client.set_tag(row.run, "mlflow.note.content", note)
            client.log_text(row.run, csv, "comparison.csv")
            client.log_text(row.run, curves, "curves.html")
        publish_gaps(self.tracker, records, table)
        return table[["code", "run", "predictors", "f1", "delta_reference"]].to_dict("records")
