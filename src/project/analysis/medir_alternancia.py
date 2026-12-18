"""¿En qué líneas publica la EMT el trayecto contrario? Medición sobre el curated.

    uv run python -m project.analysis.medir_alternancia 2026-08-20 2026-08-27 2026-09-24 2026-10-15

Trampa 014: la capa publica durante unos sondeos el `trayecto` del sentido
contrario para un bus que sigue su marcha. Aquí se cuenta SIN el tracker, solo
con el recuento de buses por (línea, trayecto) en cada sondeo:

  transferencia  un sentido pierde 1 bus, el otro gana 1, y los dos recuentos
                 vuelven a los de antes en 1-4 sondeos. Es la firma de la
                 alternancia: el bus cambia de grupo y regresa.
  bus_extra      un sentido gana 1 sin que el otro pierda y vuelve en 1-4
                 sondeos. Es lo que daría un bus de más (otro vehículo), no un
                 cambio de texto.
  control        transferencias con la serie del otro sentido desplazada 400,
                 1.100 y 1.700 sondeos (media): las coincidencias por azar, p. ej.
                 un bus que gira de verdad en cabecera mientras otro gira en la
                 otra.

`neto_por_1000` = (transferencia - control) por 1.000 posiciones de la línea.

Es una cota inferior: solo cuenta cambios limpios de ±1, y quedan fuera las
líneas que ese día publican más de dos textos de `trayecto` (variantes). La
fracción de posiciones excluidas se imprime.

Nada del pipeline importa de aquí: esto es exploración, no un stage de DVC.
"""

from __future__ import annotations

import argparse

import numpy as np
import pandas as pd

from project.config import settings

DESPLAZAMIENTOS = (400, 1100, 1700)
RACHA_MAX = 4


def _vuelve(x: np.ndarray, y: np.ndarray, i: int) -> bool:
    return any(
        x[i + k] == x[i - 1] and y[i + k] == y[i - 1] for k in range(1, RACHA_MAX + 1)
    )


def _contar(a: np.ndarray, b: np.ndarray) -> tuple[int, int]:
    """Transferencias de a hacia b y apariciones de un bus extra en b."""
    t = e = 0
    for i in range(1, len(a) - RACHA_MAX - 1):
        if a[i] - a[i - 1] == -1 and b[i] - b[i - 1] == 1 and _vuelve(a, b, i):
            t += 1
        if a[i] == a[i - 1] and b[i] == b[i - 1] + 1 and _vuelve(a, b, i):
            e += 1
    return t, e


def medir_dia(dia: str) -> tuple[pd.DataFrame, float]:
    df = pd.read_parquet(
        settings.curated_dir / "source=emt_buses" / f"date={dia}",
        columns=["snapshot_id", "ts_ingest_utc", "linea", "trayecto"],
    )
    orden = df.groupby("snapshot_id")["ts_ingest_utc"].min().sort_values()
    n = len(orden)
    df = df[df["trayecto"].notna()].copy()
    df["i"] = df["snapshot_id"].map(pd.Series(np.arange(n), index=orden.index))
    filas, excluidas = [], 0
    for linea, d in df.groupby("linea"):
        textos = d["trayecto"].unique()
        if len(textos) != 2:
            excluidas += len(d)
            continue
        ca, cb = (np.bincount(d["i"][d["trayecto"] == t], minlength=n) for t in textos)
        t1, e1 = _contar(ca, cb)
        t2, e2 = _contar(cb, ca)
        control = np.mean(
            [
                _contar(ca, np.roll(cb, s))[0] + _contar(cb, np.roll(ca, s))[0]
                for s in DESPLAZAMIENTOS
            ]
        )
        filas.append((dia, linea, len(d), t1 + t2, e1 + e2, control))
    r = pd.DataFrame(
        filas,
        columns=["dia", "linea", "posiciones", "transferencia", "bus_extra", "control"],
    )
    return r, excluidas / len(df)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("dias", nargs="+", help="YYYY-MM-DD")
    args = ap.parse_args()

    partes = []
    for dia in args.dias:
        r, excl = medir_dia(dia)
        print(
            f"{dia}: {excl:.1%} de las posiciones en líneas con más de 2 textos (excluidas)"
        )
        partes.append(r)
    r = pd.concat(partes)
    r["neto_por_1000"] = 1000 * (r["transferencia"] - r["control"]) / r["posiciones"]

    print("\nTotales por día:")
    print(
        r.groupby("dia")[["posiciones", "transferencia", "bus_extra", "control"]]
        .sum()
        .round(1)
    )

    p = r.pivot_table(index="linea", columns="dia", values="neto_por_1000").round(1)
    p["media"] = p.mean(axis=1).round(1)
    p = p.sort_values("media", ascending=False)
    print("\nNeto por 1.000 posiciones:")
    print(p.to_string())
    m = p["media"]
    print(
        f"\nlíneas: {len(m)} · >=5: {(m >= 5).sum()} · 1-5: {((m >= 1) & (m < 5)).sum()}"
        f" · <1: {(m < 1).sum()}"
    )


if __name__ == "__main__":
    main()
