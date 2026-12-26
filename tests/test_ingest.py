"""Parseo y corrección horaria de las fuentes. Corre sin red.

Guardia de las trampas 001, 002 y 003 del registro `.claude/trampas/`. Antes
vivía en `demo/selftest.py` con un `check()` casero; al portar `demo/` a
`src/project/` pasó a pytest sin cambiar ni un umbral.
"""

from __future__ import annotations

import copy
import json

import pandas as pd
import pytest

from project.ingest.sources import (
    clave_sondeo,
    haversine_m,
    local_naive_epoch_to_utc,
    local_naive_iso_to_utc,
    now_utc,
    parse,
)

FUENTES = [
    "emt_buses",
    "trafico_estado",
    "trafico_intensidad",
    "valenbisi",
    "renfe_cercanias",
    "meteo_estaciones",
]


def test_haversine_da_distancias_conocidas():
    """Una centésima de grado en València: 1.112 m al norte y 858 m al este.

    Los tests del tracker solo lo notaban de rebote (mutante 014, issue #40).
    """
    assert haversine_m(39.46, -0.37, 39.47, -0.37) == pytest.approx(1112, abs=1)
    assert haversine_m(39.46, -0.37, 39.46, -0.36) == pytest.approx(858.5, abs=1)


# --------------------------------------------------------------------------- #
# 1. Corrección de zona horaria
# --------------------------------------------------------------------------- #
def test_epoch_local_naive_a_utc_en_verano():
    """El campo `fecha` de la EMT es epoch-ms construido desde hora de pared local."""
    # fecha real observada: 1786828132000 -> hora de pared local 21:08:52 del 15/08/2026
    t = local_naive_epoch_to_utc(1786828132000)
    assert t == pd.Timestamp("2026-08-15T19:08:52Z"), f"obtenido {t}"


def test_epoch_local_naive_a_utc_en_invierno():
    """En invierno el desfase es 1 h, no 2. Aquí es donde se rompen las series."""
    t = local_naive_epoch_to_utc(pd.Timestamp("2026-01-15T09:00:00Z").value // 10**6)
    assert t == pd.Timestamp("2026-01-15T08:00:00Z"), f"obtenido {t}"


def test_iso_naive_de_renfe_a_utc():
    assert local_naive_iso_to_utc("2026-08-15T21:11:56") == pd.Timestamp(
        "2026-08-15T19:11:56Z"
    )


# --------------------------------------------------------------------------- #
# 1b. Resolución automática de la convención horaria  ·  TRAMPA 002
# --------------------------------------------------------------------------- #
def _payload_emt(fix: dict, instante_pared: str, convencion: str):
    """Fabrica un payload cuyo `fecha` sigue la convención indicada."""
    ingest = pd.Timestamp(instante_pared, tz="Europe/Madrid").tz_convert("UTC")
    real = ingest - pd.Timedelta(seconds=25)  # dato de hace 25 s
    if convencion == "YA_EN_UTC":
        epoch = int(real.timestamp() * 1000)
    else:  # hora de pared local
        pared = real.tz_convert("Europe/Madrid").tz_localize(None)
        epoch = int(pared.tz_localize("UTC").timestamp() * 1000)
    p = json.loads(json.dumps(fix["emt_buses"]))
    for f in p["features"]:
        f["attributes"]["fecha"] = epoch
    return p, ingest


@pytest.mark.parametrize(
    ("convencion", "momento", "estacion"),
    [
        ("LOCAL_NAIVE", "2026-08-16 09:00:00", "verano (CEST, +2 h)"),
        ("YA_EN_UTC", "2026-08-16 09:00:00", "verano (CEST, +2 h)"),
        ("LOCAL_NAIVE", "2026-01-16 09:00:00", "invierno (CET, +1 h)"),
        ("YA_EN_UTC", "2026-01-16 09:00:00", "invierno (CET, +1 h)"),
    ],
)
def test_detecta_la_convencion_horaria(fix, convencion, momento, estacion):
    pl, ing = _payload_emt(fix, momento, convencion)
    d = parse("emt_buses", pl, ing)
    detectada = d["tz_convencion"].iloc[0]
    lat = float(d["latencia_s"].median())
    assert detectada == convencion and 0 <= lat <= 120, (
        f"{estacion}: detectada={detectada}, latencia={lat:.0f}s"
    )


@pytest.mark.parametrize("antiguedad_s", [3_600, 86_400], ids=["1h", "1d"])
def test_dato_rancio_se_marca_dudosa_en_vez_de_adivinar(fix, antiguedad_s):
    """Un timestamp absurdo no debe elegir en silencio: se marca.

    La hora de antigüedad es la que discrimina: con un día cualquier horquilla
    lo rechaza, pero una horquilla ensanchada hasta el desfase de 2 h aceptaría
    un dato de hace una hora como UTC fresco (mutante 004 de la auditoría).
    """
    pl, ing = _payload_emt(fix, "2026-08-16 09:00:00", "YA_EN_UTC")
    for f in pl["features"]:
        f["attributes"]["fecha"] -= antiguedad_s * 1000
    d = parse("emt_buses", pl, ing)
    assert d["tz_convencion"].iloc[0] == "DUDOSA", d["tz_convencion"].iloc[0]


def test_serie_con_convenciones_alternas_ninguna_fila_desplazada(fix):
    """TRAMPA 002: la EMT alterna UTC y local naive de un sondeo al siguiente.

    Corregir con un desfase fijo deja el 20 % de las filas 2 h desplazadas, y
    eso destruye cualquier etiqueta de retraso sin lanzar una sola excepción.
    """
    lat_todas = []
    for i in range(12):
        conv = "YA_EN_UTC" if i % 4 == 0 else "LOCAL_NAIVE"
        pl, ing = _payload_emt(fix, f"2026-08-16 09:{i:02d}:00", conv)
        lat_todas += parse("emt_buses", pl, ing)["latencia_s"].tolist()
    peor = max(abs(x) for x in lat_todas)
    assert peor < 3600, f"máx |latencia| = {peor:.0f}s"


# --------------------------------------------------------------------------- #
# 2. Parsers sobre payloads con la forma real
# --------------------------------------------------------------------------- #
@pytest.mark.parametrize("clave", FUENTES)
def test_parser_devuelve_filas(fix, clave):
    df = parse(clave, fix[clave], now_utc())
    assert len(df) > 0, f"filas={len(df)}"


@pytest.mark.parametrize("clave", FUENTES)
def test_parser_tiene_ts_utc_y_ts_ingest_utc(fix, clave):
    """`ts_utc` es cuándo ocurrió el dato; `ts_ingest_utc`, cuándo lo capturamos.

    Sin esa separación no se puede medir la latencia de la fuente, y sin eso se
    le acaba dando al modelo información que en producción no tendría.
    """
    df = parse(clave, fix[clave], now_utc())
    assert {"ts_utc", "ts_ingest_utc"}.issubset(df.columns)


def test_renfe_filtra_solo_nucleo_40(fix):
    """TRAMPA 003: la raíz de Renfe es un objeto, no un array.

    Sin filtrar `nucleo == "40"` te llevas la flota nacional entera sin que nada
    falle: el DataFrame sale bien formado, solo que con trenes de toda España.
    """
    df = parse("renfe_cercanias", fix["renfe_cercanias"], now_utc())
    assert len(df) == 2, f"filas={len(df)}"


def test_renfe_retraso_min_es_numerico(fix):
    df = parse("renfe_cercanias", fix["renfe_cercanias"], now_utc())
    assert pd.api.types.is_numeric_dtype(df["retraso_min"])


def test_renfe_ts_utc_es_la_fecha_de_actualizacion_y_no_la_captura(fix):
    """`ts_utc` es cuándo publicó Renfe, no cuándo lo leímos.

    Con `fechaActualizacion` 21:11:56 local, `ts_utc` debe ser 19:11:56 UTC
    aunque la captura sea de otro día. Confundirlos borra la latencia de la
    fuente sin error alguno (mutante 008 de la auditoría).
    """
    captura = pd.Timestamp("2026-08-16T09:00:00Z")
    df = parse("renfe_cercanias", fix["renfe_cercanias"], captura)
    assert (df["ts_utc"] == pd.Timestamp("2026-08-15T19:11:56Z")).all(), df["ts_utc"]
    assert (df["ts_ingest_utc"] == captura).all()


@pytest.mark.parametrize(
    ("clave", "columna"),
    [
        ("tripId", "tripId"),
        ("codTren", "codTren"),
        ("codLinea", "codLinea"),
        ("retrasoMin", "retraso_min"),
        ("codEstAct", "codEstAct"),
        ("codEstSig", "codEstSig"),
        ("horaLlegadaSigEst", "eta_sig_est_utc"),
        ("codEstOrig", "codEstOrig"),
        ("codEstDest", "codEstDest"),
        ("porAvanc", "porAvanc"),
        ("via", "via"),
        ("latitud", "lat"),
        ("longitud", "lon"),
    ],
)
def test_renfe_tolera_trenes_de_valencia_sin_una_clave(fix, clave, columna):
    """Issue #4: Renfe omite la clave que no tiene valor, no la manda a null.

    La columna solo existe si algún tren de la flota nacional la trae; el filtro
    del núcleo quita filas, no columnas. Los 254 errores de `curar.json` hasta el
    18/10 fueron `codEstDest`, `porAvanc` y `codEstOrig`, con la flota en uno o
    dos trenes (de madrugada, o de día con la fuente degradada) y ninguno de
    València (trampa 019). Con trenes de València, `reprocesar` cuenta el error y
    tira el sondeo entero sin que nada dé la cara. Un payload sin trenes del 40
    pasaría con un parche que devolviera vacío: aquí los hay.
    """
    completo = parse("renfe_cercanias", fix["renfe_cercanias"], now_utc())
    payload = copy.deepcopy(fix["renfe_cercanias"])
    for tren in payload["trenes"]:
        del tren[clave]
    df = parse("renfe_cercanias", payload, now_utc())
    assert len(df) == 2, f"filas={len(df)}"
    assert list(df.columns) == list(completo.columns)
    assert df[columna].isna().all(), df[columna]


def test_renfe_sin_nucleo_en_toda_la_flota_falla(fix):
    """TRAMPA 003: sin `nucleo` no se sabe qué trenes son de València.

    Todo tren tiene núcleo: si falta en toda la flota, cambió el esquema.
    Completarla a nulo como las demás claves daría 0 filas sin error, y ni el
    colector sumaría `err` ni `curar.json` contaría nada.
    """
    payload = copy.deepcopy(fix["renfe_cercanias"])
    for tren in payload["trenes"]:
        del tren["nucleo"]
    with pytest.raises(KeyError, match="nucleo"):
        parse("renfe_cercanias", payload, now_utc())


@pytest.mark.parametrize("clave", ["trafico_estado", "trafico_intensidad"])
def test_filas_hueco_de_trafico_se_descartan(fix, clave):
    """TRAMPA 005: 34 de las 446 filas de la capa 192 no son tramos.

    Llegan sin `idtramo`, sin geometría y sin estado. El fixture real está
    recortado a tres filas y no trae ninguna, así que hasta la auditoría de
    09/2026 nada comprobaba que el parser las descartase: se inyectan aquí con la
    forma que tienen en el crudo (atributos a nulo, geometría nula).
    """
    limpio = parse(clave, fix[clave], now_utc())
    p = json.loads(json.dumps(fix[clave]))
    hueco = json.loads(json.dumps(p["features"][0]))
    hueco["attributes"] = dict.fromkeys(hueco["attributes"])
    hueco["geometry"] = None
    p["features"] += [hueco, json.loads(json.dumps(hueco))]

    df = parse(clave, p, now_utc())
    assert len(df) == len(limpio), f"{len(df)} filas, esperadas {len(limpio)}"
    assert df["idtramo"].notna().all()


def test_trafico_intensidad_lectura_menos_uno_es_nulo(fix):
    """-1 es el centinela de "sin lectura". Tratarlo como valor sesga la media."""
    df = parse("trafico_intensidad", fix["trafico_intensidad"], now_utc())
    assert df["lectura"].isna().sum() == 1, f"nulos={df['lectura'].isna().sum()}"


def test_emt_snapshot_id_es_el_gid_minimo_del_bloque(fix):
    df = parse("emt_buses", fix["emt_buses"], now_utc())
    assert int(df["snapshot_id"].iloc[0]) == 1659987635


# --------------------------------------------------------------------------- #
# 2b. Capa 157  ·  TRAMPA 002
# --------------------------------------------------------------------------- #
TS_METEO = pd.Timestamp("2026-11-06T17:39:20.584987Z")


def _meteo(fix: dict, desplazar_ms: int = 0) -> dict:
    p = copy.deepcopy(fix["meteo_estaciones"])
    for f in p["features"]:
        f["attributes"]["fecha_carg"] += desplazar_ms
    return p


def test_meteo_decide_la_convencion_con_la_fila_mas_fresca(fix):
    """Las de AEMET llegan con 51-91 min de retraso y no votan: decide la más
    fresca de las municipales (W01 y W02, las dos a las 17:30Z)."""
    d = parse("meteo_estaciones", _meteo(fix), TS_METEO)
    assert len(d) == 5
    assert (d["tz_convencion"] == "YA_EN_UTC").all()
    esperado = pd.to_datetime(d["fecha_carg"], unit="ms", utc=True)
    assert (d["ts_utc"] == esperado).all()
    assert d["latencia_s"].min() == pytest.approx(560.584987)


def test_meteo_con_w02_parada_decide_la_municipal_mas_fresca(fix):
    """W02 se para y su última lectura queda 100 min atrás; W01 sigue al día
    (560 s). La mediana de las dos (3.560 s) no cuadra con ninguna convención
    y daría DUDOSA a un sondeo que se puede decidir."""
    p = _meteo(fix)
    for f in p["features"]:
        if f["attributes"]["fiwareid"].startswith("W02"):
            f["attributes"]["fecha_carg"] -= 6_000_000
    d = parse("meteo_estaciones", p, TS_METEO)
    assert (d["tz_convencion"] == "YA_EN_UTC").all()
    esperado = pd.to_datetime(d["fecha_carg"], unit="ms", utc=True)
    assert (d["ts_utc"] == esperado).all()


def test_meteo_servida_en_hora_local_da_los_mismos_ts_utc(fix):
    """Mismo dato sellado en hora de pared de invierno (CET, +1 h)."""
    utc = parse("meteo_estaciones", _meteo(fix), TS_METEO)
    loc = parse("meteo_estaciones", _meteo(fix, 3_600_000), TS_METEO)
    assert (loc["tz_convencion"] == "LOCAL_NAIVE").all()
    assert (loc["ts_utc"] == utc["ts_utc"]).all()


def test_meteo_sin_las_municipales_sale_dudosa(fix):
    p = _meteo(fix)
    p["features"] = [
        f
        for f in p["features"]
        if not f["attributes"]["fiwareid"].startswith(("W01", "W02"))
    ]
    d = parse("meteo_estaciones", p, TS_METEO)
    assert len(d) == 3 and (d["tz_convencion"] == "DUDOSA").all()


def test_meteo_de_aemet_en_hora_local_no_se_lee_como_utc(fix):
    """En invierno, con la capa en hora local y sin W01/W02, una lectura de AEMET
    con 61 min de retraso real se lee como UTC con 1 min de latencia y el
    sondeo entero queda +1 h: sin las municipales la convención es DUDOSA."""
    p = _meteo(fix, 3_600_000)
    p["features"] = [
        f
        for f in p["features"]
        if not f["attributes"]["fiwareid"].startswith(("W01", "W02"))
    ]
    fresca = max(f["attributes"]["fecha_carg"] for f in p["features"]) - 3_600_000
    ts = pd.Timestamp(fresca, unit="ms", tz="UTC") + pd.Timedelta(minutes=61)
    d = parse("meteo_estaciones", p, ts)
    assert len(d) == 3 and (d["tz_convencion"] == "DUDOSA").all()


def test_meteo_sin_features_devuelve_vacio(fix):
    assert parse("meteo_estaciones", {"features": []}, TS_METEO).empty


def test_meteo_una_estacion_sin_fecha_no_rompe_las_demas(fix):
    p = _meteo(fix)
    p["features"][0]["attributes"]["fecha_carg"] = None
    d = parse("meteo_estaciones", p, TS_METEO)
    assert d["ts_utc"].isna().sum() == 1
    assert (d["tz_convencion"] == "YA_EN_UTC").all()


def test_la_estacion_que_llega_tarde_es_un_sondeo_nuevo(fix):
    """06/11, 17:39 -> 17:41 UTC: W03 publica su lectura de las 16:10 con el
    máximo aún en las 17:30 (W01). Con la clave por el máximo, en 4 h se
    perdieron 3 lecturas de W02 y 12 entraron 4-6 min tarde."""
    antes = _meteo(fix)
    despues = copy.deepcopy(antes)
    w03 = next(
        f for f in despues["features"] if f["attributes"]["fiwareid"].startswith("W03")
    )
    w03["attributes"]["fecha_carg"] = 1793981400000
    a = parse("meteo_estaciones", antes, TS_METEO)
    d = parse("meteo_estaciones", despues, TS_METEO)
    assert a["ts_utc"].max() == d["ts_utc"].max()
    assert clave_sondeo(a, TS_METEO) != clave_sondeo(d, TS_METEO)


@pytest.mark.parametrize("clave", ["trafico_estado", "trafico_intensidad"])
def test_la_clave_del_trafico_sigue_siendo_el_instante_de_captura(fix, clave):
    """El tráfico también trae `fiwareid`, en ~410 filas: una clave por pares
    serían ~20-25 KB por sondeo y cientos de MB en la memoria del colector."""
    ts = pd.Timestamp("2026-11-06T17:39:20Z")
    assert clave_sondeo(parse(clave, fix[clave], ts), ts) == str(ts)


# --------------------------------------------------------------------------- #
# 4. `gid` NO identifica al vehículo  ·  TRAMPA 001
# --------------------------------------------------------------------------- #
def test_gids_de_sondeos_consecutivos_son_disjuntos(fix):
    """TRAMPA 001: `gid` identifica al refresco, no al vehículo.

    La tabla se trunca y se reinserta entera en cada sondeo, así que la
    intersección de gids entre dos sondeos consecutivos es exactamente cero.
    Solo vale como `snapshot_id`; la identidad hay que inferirla.
    """
    b0, b1 = set(fix["bloques_gid"]["t0"]), set(fix["bloques_gid"]["t1"])
    assert len(b0 & b1) == 0, f"intersección={len(b0 & b1)}"


def test_los_bloques_de_gid_son_contiguos(fix):
    """Contiguos y disjuntos: la firma de un truncate + reinsert."""
    b0, b1 = set(fix["bloques_gid"]["t0"]), set(fix["bloques_gid"]["t1"])
    assert min(b1) - max(b0) == 1, f"salto={min(b1) - max(b0)}"


# ---------------------------------------------------------------------------
# Versiones archivadas (Transitland): cobertura por calendario, sin red
# ---------------------------------------------------------------------------


def test_transitland_resume_cobertura_y_reconoce_versiones_locales():
    from datetime import date
    from pathlib import Path

    from project.ingest.transitland import resumir

    def fv(sha, capturada, ini, fin):
        return {
            "sha1": sha,
            "fetched_at": f"{capturada}T00:14:05Z",
            "earliest_calendar_date": ini,
            "latest_calendar_date": fin,
        }

    fvs = [
        fv("c", "2026-09-10", "2026-09-08", "2026-10-09"),
        fv("b", "2026-09-02", "2026-07-24", "2026-09-30"),
        fv("a", "2026-08-01", "2026-07-24", "2026-08-30"),
        fv("c", "2026-09-10", "2026-09-08", "2026-10-09"),  # repetida entre páginas
    ]
    filas = resumir(
        fvs, {"b": Path("emt_google_transit.zip")}, date(2026, 8, 31), date(2026, 9, 7)
    )
    assert [f["sha1"] for f in filas] == ["a", "b", "c"]
    assert [f["cobertura"] for f in filas] == ["", "total", ""]
    assert [f["local"] for f in filas] == ["", "emt_google_transit.zip", ""]

    parcial = resumir(fvs, {}, date(2026, 9, 5), date(2026, 9, 11))
    assert [f["cobertura"] for f in parcial] == ["", "total", "parcial"]
