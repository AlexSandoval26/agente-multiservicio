"""Brechas de validación externa sobre métricas agregadas de MLflow."""

import math

from plotly.subplots import make_subplots


def gaps(metrics):
    """Una brecha positiva representa deterioro en validación."""
    result = {}
    for key in ("f1", "f1_half", "roc_auc", "average_precision", "brier"):
        train, valid = metrics["train_" + key], metrics[key]
        if not (0 <= train <= 1 and 0 <= valid <= 1):
            raise ValueError(f"Métrica fuera de rango: {key}")
        name = "f1_gap_half" if key == "f1_half" else key + "_gap"
        result[name] = valid - train if key == "brier" else train - valid
    if metrics["f1"]:
        result["f1_gap_relative"] = result["f1_gap"] / metrics["f1"]
    for key, value in result.items():
        if key in metrics and not math.isclose(value, metrics[key], abs_tol=1e-12):
            raise ValueError(f"Brecha previamente registrada incompatible: {key}")
    return result


def dashboard(table):
    names = table.recipe.str.removesuffix(":v1").tolist()
    train, valid = table.train_f1.tolist(), table.f1.tolist()
    gap = (table.f1_gap * 100).tolist()
    half = (table.f1_gap_half * 100).tolist()
    fig = make_subplots(rows=2, cols=2, vertical_spacing=.24, horizontal_spacing=.17,
                        subplot_titles=("F1 al mismo umbral", "Brecha al umbral elegido",
                                        "Rendimiento y brecha", "Efecto del umbral"))
    for row, x, label in [(1, train, "F1 de entrenamiento"), (2, gap, "Brecha de F1 (pp)")]:
        fig.add_scatter(x=x, y=valid, mode="markers", text=names, showlegend=False,
                        marker=dict(size=11, color="#006d77"), row=row, col=1,
                        hovertemplate="%{text}<br>%{x:.5f} · %{y:.5f}<extra></extra>")
        fig.update_xaxes(title_text=label, row=row, col=1)
        fig.update_yaxes(title_text="F1 de validación", row=row, col=1)
    # Limitar la diagonal al intervalo visible para no comprimir el F1 de validación.
    low, high = min(valid), max(valid)
    fig.add_scatter(x=[low, high], y=[low, high], mode="lines", name="Igualdad",
                    line=dict(dash="dot", color="gray"), row=1, col=1)
    fig.add_vline(x=0, line_dash="dot", row=2, col=1)
    for row in (1, 2):
        fig.add_bar(y=names, x=gap, orientation="h", name="Corte elegido", showlegend=row == 2,
                    marker_color="#006d77", row=row, col=2)
        fig.update_xaxes(title_text="Entrenamiento menos validación (pp)", row=row, col=2)
    fig.add_bar(y=names, x=half, orientation="h", name="Corte 0,5", marker_color="#c75b26",
                row=2, col=2)
    fig.update_layout(template="plotly_white", height=920, barmode="group",
                      title="Validación externa · Brechas de F1 en puntos porcentuales",
                      legend=dict(orientation="h", y=-.13))
    return fig.to_html(include_plotlyjs=True, div_id="brechas-v1")
