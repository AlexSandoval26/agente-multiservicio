"""Tablas agregadas de los mapas que aprendió cada rama."""

import pandas as pd

from transformations.features import Bins, WoE


def exact_label(rule, code):
    if code < 2:
        return rule["labels"][code]
    pos = code - 2
    if "levels" in rule:
        levels = rule["levels"]
        return repr(levels[pos]) if pos < len(levels) else "Otros"
    cuts = rule["cuts"]
    low = repr(cuts[pos - 1]) if pos else "−∞"
    high = repr(cuts[pos]) if pos < len(cuts) else "+∞"
    return f"({low}, {high}]"


def rows(branch, rules, encoder):
    for name, tables in encoder.tables_.items():
        for column, table in tables.items():
            rule = rules[column]
            total = int(table[["zeros", "ones"]].sum().sum())
            for code in range(len(rule["labels"])):
                entry = table.loc[code] if code in table.index else None
                zeros = int(entry.zeros) if entry is not None else 0
                ones = int(entry.ones) if entry is not None else 0
                n = zeros + ones
                status = "ok" if zeros and ones else ("separación" if n else "sin soporte")
                extra = {}
                if encoder.missing_strategy:
                    reason = "intervalo observado"
                    if not n:
                        reason = "sin soporte, neutro"
                    elif code == 0:
                        reason = encoder.missing_strategy if table.attrs["k"] else "todo ausente, neutro"
                    extra = dict(missing_strategy=encoder.missing_strategy, reason=reason,
                                 k=table.attrs["k"], reference_rate=table.attrs["reference_rate"],
                                 woe_calculated=entry.woe_calculated if n else None)
                yield dict(branch=branch, variable=column, strategy=encoder.strategy,
                           alpha=encoder.alpha, map=name, code=code, interval=exact_label(rule, code),
                           count=n, frequency=n / total, zeros=zeros, ones=ones,
                           rate=ones / n if n else None, woe=entry.woe if n else 0.,
                           iv_raw=entry.iv_raw if n else None,
                           iv_applied=entry.iv_applied if n else None, status=status, **extra)


def report(model):
    records = []
    for branch, pipe, _ in model["features"].transformers_:
        if branch == "remainder":
            continue
        for _, step in pipe.steps:
            if isinstance(step.fitted_, Bins):
                rules = step.fitted_.rules_
            if isinstance(step.fitted_, WoE):
                records.extend(rows(branch, rules, step.fitted_))
    return pd.DataFrame(records)
