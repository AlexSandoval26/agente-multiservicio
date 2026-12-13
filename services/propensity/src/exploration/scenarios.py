"""Poblaciones de referencia para interpretar la etiqueta histórica."""

from shared.schema import CLIENT, EVENT, TARGET


def scenarios(frame):
    accepted = frame[EVENT].isin(["a_uno_tipo_1", "b_uno_tipo_2"])
    rejected = frame[EVENT].eq("d_cero_tipo_1")
    known = accepted | rejected
    if not frame.loc[known, TARGET].eq(accepted[known].astype(int).astype(str)).all():
        raise ValueError("Revisar correspondencia entre evento y etiqueta.")
    for name, mask in [
        ("Etiqueta suministrada", frame[TARGET].isin(["0", "1"])),
        ("Sin oferta desconocida", known | frame[EVENT].eq("c_uno_tipo_3")),
        ("Aceptación o rechazo explícitos", known),
    ]:
        rows = frame.loc[mask]
        yield name, len(rows), rows[CLIENT].nunique(), int(rows[TARGET].eq("1").sum())
