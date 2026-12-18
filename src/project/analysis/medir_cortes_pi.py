"""¿Cuánto se pierde en cada daño del crudo? Bitácora 069, solo lectura.

    uv run python -m project.analysis.medir_cortes_pi

Un miembro gzip cortado o un bloque a ceros (trampa 023) es la huella de un corte
de luz en la Pi a media escritura. Lo que se pierde no es ese miembro, sino el
tiempo que la Pi tarda en volver a capturar. Por cada daño se imprime el hueco
entre el sondeo anterior y el siguiente, y los sondeos que faltan según el paso
mediano del fichero.
"""

import argparse
import json

import pandas as pd

from project.config import settings
from project.ingest.sources import SOURCES, miembros_gzip


def danos(fichero) -> list[dict]:
    ts, marcas = [], []
    for tipo, valor, _ in miembros_gzip(fichero.read_bytes()):
        if tipo == "miembro":
            linea = valor.decode("utf-8").split("\n")[0]
            if linea:  # hay miembros vacíos, como `read_raw` los salta
                ts.append(pd.Timestamp(json.loads(linea)["ts_ingest_utc"]))
        elif tipo == "roto" or valor.tobytes().count(0) == len(valor):
            marcas.append((tipo, len(ts)))
    paso = pd.Series(ts).diff().dt.total_seconds().median()
    filas = []
    for tipo, i in marcas:
        if 0 < i < len(ts):
            hueco = (ts[i] - ts[i - 1]).total_seconds()
            filas.append(
                {"desde": ts[i - 1], "tipo": tipo, "hueco_s": hueco, "paso_s": paso}
            )
    return filas


def main(fuentes: list[str]) -> None:
    filas = []
    for s in fuentes:
        for f in sorted((settings.raw_dir / f"source={s}").glob("date=*/*.ndjson.gz")):
            filas += [{"fuente": s, **d} for d in danos(f)]
    t = pd.DataFrame(filas)
    if t.empty:
        print("sin daños")
        return
    t["faltan"] = (t["hueco_s"] / t["paso_s"] - 1).round().astype(int)
    print(t.to_string(index=False))
    print(t.groupby("fuente").agg(danos=("tipo", "size"), faltan=("faltan", "sum")))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument(
        "--sources",
        nargs="*",
        default=[k for k in SOURCES if k != "meteo_estaciones"],
    )
    main(p.parse_args().sources)
