"""Mapa de IV y contraste de sustituciones sobre la candidata de 13 variables."""

import json
import sys

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from sklearn.metrics import normalized_mutual_info_score

from catalog.datasets import ROOT
from evaluation.profile_round import paired_intervals, verify_reference
from evaluation.remaining_round import RemainingRound
from pipelines.cache import digest
from sampling.selection import clients
from shared.provenance import code_hashes
from shared.schema import PERIOD
from transformations.features import WoE
from transformations.woe_report import exact_label
from validation.feature_stats import assign, divergence, intervals

PRODUCT = "history_producto"
APP = "history_aplicativo"
SEGMENT = "history_segmento"
MANAGEMENT = "development_descripcion_ranking_mejor_ult"
SECOND = "development_descripcion_ranking_post_ult"
DELINQUENCY = "development_dias_mora_fin"
OVERDUE = "development_vencido_sobre_saldo"
BANK = "development_banca"
OFFER = "development_desc_alternativa1"
SWAPS = [
    {PRODUCT: APP},
    {PRODUCT: SEGMENT},
    {MANAGEMENT: SECOND},
    {MANAGEMENT: BANK},
    {DELINQUENCY: "development_max_mora"},
    {PRODUCT: APP, MANAGEMENT: SECOND},
    {PRODUCT: SEGMENT, MANAGEMENT: SECOND},
]
ADDITIONS = [OVERDUE, OFFER, SEGMENT]


def bin_counts(codes, y, size):
    return np.column_stack([np.bincount(codes[y == target], minlength=size) for target in (0, 1)])


def measure(codes, y, size, train_weights):
    # El IV mensual describe asociaciones dentro de los intervalos de entrenamiento.
    # La contribución con pesos congelados conserva el signo de entrenamiento.
    raw = bin_counts(codes, y, size)
    active = raw.sum(axis=1) > 0
    if not len(codes) or np.any(raw.sum(axis=0) == 0):
        return raw, None, None
    smooth = raw[active] + .5
    shares = smooth / smooth.sum(axis=0)
    weights = np.log(shares[:, 1] / shares[:, 0])
    weights[active.nonzero()[0] == 0] = 0.
    diff = shares[:, 1] - shares[:, 0]
    observed = raw / raw.sum(axis=0)
    shift = observed[:, 1] - observed[:, 0]
    return raw, float(diff @ weights), float(shift @ train_weights)


def summarize(population, fields, examined):
    fit, y, train_keys = population.train
    valid, z, valid_keys = population.validation
    targets = y.to_numpy(), z.to_numpy()
    splits = [(m, i, np.flatnonzero(keys[PERIOD].eq(m).to_numpy()))
              for i, keys in enumerate((train_keys, valid_keys)) for m in keys[PERIOD].unique()]
    mapping, bin_rows, monthly, compact = [], [], [], {}
    for field in fields:
        scheme = intervals(fit[field])
        size = len(scheme["labels"])
        codes = [assign(frame[field], scheme) for frame in [fit, valid]]
        raw = bin_counts(codes[0], targets[0], size)
        encoder = WoE(folds=5, alpha=.5, missing_strategy="neutral")
        encoder.fit(pd.DataFrame({field: codes[0]}, index=y.index), y)
        table = encoder.tables_["train"][field].reindex(range(size))
        train_woe = table.woe.fillna(0).to_numpy()
        pure = ((raw == 0).any(axis=1) & (raw.sum(axis=1) > 0))
        support = raw.sum(axis=1)
        observed = support.sum() - support[0]
        novel = (len(scheme["levels"]) + 2) if "levels" in scheme else None
        for idx, (zeros, ones) in enumerate(raw):
            val = table.iv_applied.iloc[idx]
            bin_rows.append(dict(variable=field, code=idx, interval=exact_label(scheme, idx),
                                 n0=int(zeros), n1=int(ones), separation=bool(pure[idx]),
                                 woe=float(train_woe[idx]), iv=float(val) if pd.notna(val) else None))
        mapping.append(dict(variable=field, iv_train=float(table.iv_applied.sum()),
                            iv_raw=float(table.iv_raw.sum()) if not pure.any() else None,
                            observed_train=int(observed), levels_train=int((support[1:] > 0).sum()),
                            pure_bins=int(pure.sum()), pure_rows=int(support[pure].sum()),
                            smallest_observed_bin=int(min(support[1:][support[1:] > 0], default=0)),
                            observed_nov=int(np.count_nonzero(codes[1]))))
        prior = support / support.sum()
        for month, role, idx in splits:
            example = codes[role][idx]
            counts, iv, frozen = measure(example, targets[role][idx], size, train_woe)
            monthly.append(dict(variable=field, month=month, rows=len(idx),
                                observed=int(np.count_nonzero(example)), iv=iv,
                                frozen_woe_contrast=frozen,
                                unseen=int((example == novel).sum()) if novel is not None else 0,
                                js_bits=divergence(prior, counts.sum(axis=1) / len(idx))["js"]))
        if field in examined:
            compact[field] = codes[0]
    pairs = []
    for j, left in enumerate(compact):
        for right in list(compact)[j+1:]:
            a, b = compact[left], compact[right]
            common = (a != 0) & (b != 0)
            joint = (a != 0) | (b != 0)
            nmi = (normalized_mutual_info_score(a[common], b[common])
                   if len(np.unique(a[common])) > 1 and len(np.unique(b[common])) > 1 else None)
            pairs.append(dict(left=left, right=right, both_observed=int(common.sum()),
                              availability_jaccard=float(common.sum() / joint.sum()) if joint.any() else None,
                              nmi_observed=nmi))
    return mapping, monthly, bin_rows, pairs


def switches(config, replacements, additions=(), kinds=None):
    branches = {name: dict(branch, columns=[replacements.get(f, f) for f in branch["columns"]])
                for name, branch in config["branches"].items()}
    for field in additions:
        branch = "woe" if kinds[field] == "categorical" else "numerico"
        branches[branch]["columns"].append(field)
    return branches


def map_report(original, config, prior, population):
    base = [f for branch in config["branches"].values() for f in branch["columns"]]
    examined = set(base + ADDITIONS + [f for swap in SWAPS for f in swap.values()])
    all_fields = list(dict.fromkeys(base + prior["eligible"]))
    mapping, months, bins, pairs = summarize(population, all_fields, examined)
    source = dict(reference=original.info.run_id, remaining=prior["audit"], train=prior["train"],
                  validation=prior["validation"], variables=len(mapping),
                  source_code=code_hashes("evaluation/iv_round.py", "evaluation/remaining_round.py",
                                          "preparation/remaining.py", "validation/feature_stats.py",
                                          "transformations/features.py", "transformations/woe_report.py"))
    source["audit"] = digest([source, mapping, months, bins, pairs])
    output = ROOT / "reports/004-iv" / source["audit"]
    output.mkdir(parents=True, exist_ok=True)
    summary = pd.DataFrame(mapping).sort_values("iv_train", ascending=False)
    monthly = pd.DataFrame(months)
    for name, frame in [("iv", summary), ("iv-mensual", monthly), ("categorias", pd.DataFrame(bins)),
                        ("dependencia", pd.DataFrame(pairs))]:
        frame.to_csv(output / (name + ".csv"), index=False)
    matrix = monthly.pivot(index="variable", columns="month", values="iv").reindex(summary.variable)
    figure = go.Figure(go.Heatmap(x=["Entrenamiento", *matrix.columns], y=summary.variable,
                                 z=np.column_stack([summary.iv_train, matrix]), colorscale="Blues",
                                 hovertemplate="%{y}<br>%{x}<br>IV %{z:.5f}<extra></extra>"))
    figure.update_layout(title="IV por variable y mes", yaxis=dict(autorange="reversed"),
                         height=max(650, 22*len(summary)), margin=dict(l=350))
    figure.write_html(output / "mapa-iv.html", include_plotlyjs=True)
    (output / "audit.json").write_text(json.dumps(source, indent=2, ensure_ascii=False))
    return source, output


class IVRound(RemainingRound):
    prefix = "iv-v1-"
    section = "iv"

    def start(self, run, config):
        super().start(run, config)
        client = self.tracker.client
        for name, value in self.changes[-1].items():
            client.set_tag(run, name, value)


def execute_iv(tracker, runner, original, folder, prior, population, audit_only=False):
    cfg = json.loads((folder.parent / "recipe.json").read_text())
    if original.data.tags.get("experiment_code") != "EXP-111":
        raise ValueError("La ronda requiere el control EXP-111.")
    if (not {PRODUCT, MANAGEMENT}.issubset(cfg["branches"]["woe"]["columns"])
            or DELINQUENCY not in cfg["branches"]["numerico"]["columns"]):
        raise ValueError("Las ramas del control no coinciden.")
    report, output = map_report(original, cfg, prior, population)
    print(f"Mapa de {report['variables']} variables en {output}", file=sys.stderr, flush=True)
    if audit_only:
        return report
    population.info = dict(population.info, iv_audit=report["audit"])
    batch = IVRound(tracker, report, original.info.run_id)
    batch.changes, batch.secondary = [], {}
    results, configs = [], []
    head = original.info.run_id

    def run(replacements=None, additions=(), parent=0):
        i = len(results)
        label = 111 if not i else 115 + i
        name = f"EXP-{label:03d}"
        batch.codes.append(name)
        batch.fields.append([(f, "") for f in [*(replacements or {}).values(), *additions]])
        batch.changes.append(dict(reemplazar=json.dumps(replacements or {}, ensure_ascii=False),
                                  agregar=", ".join(additions)))
        if i:
            current = configs[parent]
            config = dict(current, recipe=f"iv-{label}:v1", reference=current["recipe"],
                          hypothesis=f"Contrastar {batch.changes[-1]}",
                          branches=switches(current, replacements or {}, additions, prior["types"]))
            batch.parents[name] = batch.codes[parent]
            if parent:
                batch.secondary[name] = "EXP-111"
            batch.reference = results[parent]["run"]
        else:
            config = cfg
        result, _ = runner(tracker, config, None, None, population.profile, population, batch)
        results.append(result)
        configs.append(config)
        print(f"{name} F1 {result['f1']:.6f} {batch.changes[-1]}", file=sys.stderr, flush=True)
        return i

    run()
    record, model = tracker.candidate(results[0]["run"])
    verify_reference(original, record, json.loads((folder.parent / "estimator.json").read_text()),
                     json.loads((model.parent / "estimator.json").read_text()))
    tracker.compare(results[0]["run"], head)
    for replacement in SWAPS:
        run(replacement)

    _, target, keys = population.validation
    y, ids = target.to_numpy(), clients(keys).to_numpy()

    def accepted(left, right):
        predictions = [batch.scores[i] >= results[i]["threshold"] for i in (right, left)]
        return paired_intervals(ids, y, predictions)[1, 0] > 0

    best = max(range(len(results)), key=lambda i: results[i]["f1"])
    selected = best if best and accepted(best, 0) else 0
    parent = selected
    present = {f for b in configs[parent]["branches"].values() for f in b["columns"]}
    adds = [run(additions=[f], parent=parent) for f in ADDITIONS if f not in present]
    if adds:
        best = max(adds, key=lambda i: results[i]["f1"])
        if accepted(best, parent):
            selected = best
    summary = batch.publish(population, [])
    summary.update(selected=batch.codes[selected], replacements_and_additions=dict(zip(batch.codes, batch.changes)),
                   selected_variables={k: b["columns"] for k, b in configs[selected]["branches"].items()})
    (output / (summary["round_id"] + ".json")).write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    for run_id in {results[0]["run"], results[selected]["run"]}:
        tracker.client.log_artifacts(run_id, str(output), "iv-map")
    return summary
