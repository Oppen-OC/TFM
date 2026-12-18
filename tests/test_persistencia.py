"""Persistencia del corpus: lo único que no se puede arreglar después.

Ninguna fuente guarda histórico. Si el colector parsea antes de guardar el crudo,
sobrescribe en vez de añadir o deduplica mal, el daño no da la cara —el proceso
sigue vivo y el Parquet sale bien formado— y lo perdido no vuelve. Hasta la
auditoría de 09/2026 no había un solo test sobre esta capa: sus nueve mutantes
pasaban la suite en verde (`docs/11_auditoria_tests.md`). Cada test de aquí
detecta al menos uno de ellos.

Todo corre sin red y en `tmp_path`. El colector guarda estado en globales de
módulo (`BUFFER`, `VISTOS`, `PARAR`...); la fixture `colector` los aísla.
"""

from __future__ import annotations

import asyncio
import copy
import dataclasses
import gzip
import io
import itertools
import json
import zipfile
from collections import defaultdict, deque
from pathlib import Path

import httpx
import pandas as pd
import pytest

from project import gtfs
from project.ingest import collect, reprocesar, sources

T0 = pd.Timestamp("2026-08-16T10:00:00Z")


@pytest.fixture
def colector(monkeypatch):
    """El módulo `collect` con su estado global vacío y aislado del resto."""
    monkeypatch.setattr(collect, "BUFFER", defaultdict(list))
    monkeypatch.setattr(
        collect, "VISTOS", defaultdict(lambda: deque(maxlen=collect.MAX_VISTOS))
    )
    monkeypatch.setattr(collect, "VISTOS_SET", defaultdict(set))
    monkeypatch.setattr(collect, "STATS", defaultdict(collect.STATS.default_factory))
    monkeypatch.setattr(collect, "ULTIMO_FLUSH", {})
    monkeypatch.setattr(collect, "PARAR", asyncio.Event())
    return collect


def _lineas(ruta: Path) -> list[dict]:
    with gzip.open(ruta, "rt", encoding="utf-8") as fh:
        return [json.loads(x) for x in fh]


# --------------------------------------------------------------------------- #
# Crudo
# --------------------------------------------------------------------------- #
def test_el_crudo_se_guarda_aunque_el_parser_falle(tmp_path, colector):
    """El orden importa: primero el crudo, después el parseo.

    Si el esquema de la fuente cambia y el parser revienta, el payload tiene que
    estar ya en disco para reprocesarlo cuando se arregle. Con el orden invertido
    se pierde exactamente el dato que habría explicado el fallo.
    """
    roto = {
        "features": [
            {"attributes": {"gid": 1, "linea": "1"}, "geometry": {"x": 0, "y": 0}}
        ]
    }

    def responder(request: httpx.Request) -> httpx.Response:
        colector.PARAR.set()  # una sola vuelta del bucle
        return httpx.Response(200, json=roto)

    async def una_vuelta() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(responder)) as c:
            await colector.sondear(c, "emt_buses", tmp_path)

    asyncio.run(una_vuelta())

    crudos = list((tmp_path / "raw").rglob("*.ndjson.gz"))
    assert len(crudos) == 1, "el payload que no parsea no llegó al crudo"
    assert [x["payload"] for x in _lineas(crudos[0])] == [roto]
    assert colector.STATS["emt_buses"]["err"] >= 1, "el fallo de parseo no se contó"


def test_un_parser_que_falla_no_espacia_el_crudo(tmp_path, colector, monkeypatch):
    """El retroceso es para la fuente caída, no para el parser roto (issue #5).

    Una fuente que contesta con un payload ya guardado no está caída. Si el fallo
    del parser contara como uno de red, la espera se doblaría hasta 16 periodos y
    el crudo, lo único que no se recaptura, se muestrearía a 1/16: pasó con los
    33 `KeyError` de `parse_renfe` del 26/09. Los dos primeros sondeos (500)
    fijan que el retroceso ante una fuente caída sigue en pie.
    """
    p = sources.SOURCES["emt_buses"].period_s
    servidos = iter([500, 500, 200, 200])
    esperas: list[float] = []

    def responder(request: httpx.Request) -> httpx.Response:
        return httpx.Response(next(servidos), json={"features": []})

    def parse_roto(*_):
        raise KeyError("codEstDest")

    async def dormir(segundos: float) -> None:
        esperas.append(segundos)
        if len(esperas) == 4:
            colector.PARAR.set()

    monkeypatch.setattr(colector, "parse", parse_roto)
    monkeypatch.setattr(colector, "dormir", dormir)

    async def vueltas() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(responder)) as c:
            await colector.sondear(c, "emt_buses", tmp_path)

    asyncio.run(vueltas())

    assert esperas == [2 * p, 4 * p, p, p], "el fallo del parser espació el sondeo"
    crudos = list((tmp_path / "raw").rglob("*.ndjson.gz"))
    assert sum(len(_lineas(f)) for f in crudos) == 2
    assert colector.STATS["emt_buses"]["err"] == 4


def test_append_raw_anade_y_read_raw_devuelve_todo(tmp_path):
    """Tres sondeos del mismo día: tres payloads, en orden, idénticos."""
    payloads = [{"n": i, "texto": "ñ"} for i in range(3)]
    for i, p in enumerate(payloads):
        sources.append_raw(tmp_path, "valenbisi", p, T0 + pd.Timedelta(minutes=5 * i))

    (fichero,) = list((tmp_path / "raw").rglob("*.ndjson.gz"))
    leido = list(sources.read_raw(fichero))
    assert [p for _, p in leido] == payloads
    assert [t for t, _ in leido] == [T0 + pd.Timedelta(minutes=5 * i) for i in range(3)]


def test_el_crudo_se_particiona_por_instante_de_captura(tmp_path):
    """La partición es el día UTC de `ts_ingest`, no el del reloj de pared.

    Reprocesar un día tiene que encontrar sus payloads en su partición aunque se
    haya escrito otro día, y un sondeo a las 23:59:50 no puede acabar en la del
    día siguiente porque el disco tardó en escribir.
    """
    sources.append_raw(
        tmp_path, "renfe_cercanias", {"n": 0}, pd.Timestamp("2026-08-16T23:59:50Z")
    )
    sources.append_raw(
        tmp_path, "renfe_cercanias", {"n": 1}, pd.Timestamp("2026-08-17T00:00:10Z")
    )

    dias = sorted(p.parent.name for p in (tmp_path / "raw").rglob("*.ndjson.gz"))
    assert dias == ["date=2026-08-16", "date=2026-08-17"]


def test_read_raw_salta_el_relleno_de_ceros_entre_miembros(tmp_path):
    """Un corte de corriente deja un bloque a ceros entre dos miembros gzip.

    Es lo que hay en siete ficheros reales de agosto. `zcat` se para ahí y cuenta
    menos de lo que hay; `read_raw` debe seguir leyendo, porque de eso depende que
    `reprocesar` no mutile esos días (`docs/bitacora/011-el-crudo-esta-integro-y-ningun-test-lo-guarda.md`).
    Sin mutante en el catálogo: fija un comportamiento de la biblioteca estándar
    del que el corpus depende, para que un cambio de lector no lo rompa en silencio.
    """
    for i in range(2):
        sources.append_raw(tmp_path, "emt_buses", {"n": i}, T0)
    (fichero,) = list((tmp_path / "raw").rglob("*.ndjson.gz"))
    with open(fichero, "ab") as fh:
        fh.write(b"\x00" * 2028)
    sources.append_raw(tmp_path, "emt_buses", {"n": 2}, T0)

    assert [p["n"] for _, p in sources.read_raw(fichero)] == [0, 1, 2]


def _crudo_con_un_miembro_danado(tmp_path, n: int, danado: int, ceros: bool) -> Path:
    """`n` sondeos con `append_raw`; el miembro `danado` queda cortado a la mitad
    (lo que deja un corte de luz a media escritura, con el colector añadiendo
    después) o, con `ceros`, sustituido por un bloque a cero de su mismo tamaño."""
    fronteras = []
    for i in range(n):
        f = sources.append_raw(
            tmp_path, "valenbisi", {"n": i}, T0 + pd.Timedelta(minutes=i)
        )
        fronteras.append(f.stat().st_size)
    datos = f.read_bytes()
    ini, fin = ([0, *fronteras])[danado], fronteras[danado]
    hueco = b"\x00" * (fin - ini) if ceros else datos[ini : (ini + fin) // 2]
    f.write_bytes(datos[:ini] + hueco + datos[fin:])
    return f


def test_read_raw_salta_un_miembro_cortado_a_mitad_de_fichero(tmp_path):
    """Trampa 023: un corte de luz deja un miembro gzip a medias y el sondeo
    siguiente justo detrás. `gzip.open` sobre el fichero entero da `zlib.error`
    tras leer el 36-45 % del día (cinco días del crudo de la Pi, issue #36); por
    miembros se pierde solo el sondeo cortado, y se cuenta."""
    f = _crudo_con_un_miembro_danado(tmp_path, 6, danado=2, ceros=False)
    danos = {}

    leido = list(sources.read_raw(f, danos))

    assert [p["n"] for _, p in leido] == [0, 1, 3, 4, 5]
    assert [t for t, _ in leido] == [
        T0 + pd.Timedelta(minutes=i) for i in (0, 1, 3, 4, 5)
    ]
    assert danos == {"cortados": 1}


def test_read_raw_cuenta_el_miembro_sustituido_por_ceros(tmp_path):
    """El otro rastro del corte de luz: el bloque asignado queda a cero. Se salta
    como siempre, pero ya no en silencio."""
    f = _crudo_con_un_miembro_danado(tmp_path, 6, danado=2, ceros=True)
    danos = {}

    assert [p["n"] for _, p in sources.read_raw(f, danos)] == [0, 1, 3, 4, 5]
    assert danos == {"ceros": 1}


@pytest.mark.parametrize(
    "cola, cae",
    [
        (b"\x1f\x8b", True),  # el colector solo ha escrito la cabecera
        (b"\x00" * 600, False),  # relleno de ceros al final: no es la cola
    ],
)
def test_read_raw_distingue_la_cola_del_relleno(tmp_path, cola, cae):
    f = sources.append_raw(tmp_path, "valenbisi", {"n": 0}, T0)
    with open(f, "ab") as fh:
        fh.write(cola)
    if cae:
        with pytest.raises(EOFError):
            list(sources.read_raw(f))
    else:
        assert [p["n"] for _, p in sources.read_raw(f)] == [0]


def test_read_raw_salta_la_basura_no_nula_a_mitad_y_la_cuenta_como_cortado(tmp_path):
    f = sources.append_raw(tmp_path, "valenbisi", {"n": 0}, T0)
    with open(f, "ab") as fh:
        fh.write(b"basura\x00\x01")
    sources.append_raw(tmp_path, "valenbisi", {"n": 1}, T0)
    danos = {}
    assert [p["n"] for _, p in sources.read_raw(f, danos)] == [0, 1]
    assert danos == {"cortados": 1}


def test_read_raw_lee_entero_el_ultimo_miembro_sin_salto_de_linea_extra(tmp_path):
    """El JSON va con `ensure_ascii=False`: un U+2028 dentro de un texto no es un
    fin de línea (`str.splitlines` sí lo cortaría)."""
    sources.append_raw(tmp_path, "valenbisi", {"t": "a\u2028b\x85c"}, T0)
    (f,) = list((tmp_path / "raw").rglob("*.ndjson.gz"))
    assert [p for _, p in sources.read_raw(f)] == [{"t": "a\u2028b\x85c"}]


# --------------------------------------------------------------------------- #
# Deduplicación
# --------------------------------------------------------------------------- #
def test_recordar_descarta_el_snapshot_repetido(colector):
    assert colector.recordar("emt_buses", 1659987635) is True
    assert colector.recordar("emt_buses", 1659987635) is False
    assert colector.recordar("renfe_cercanias", 1659987635) is True, "fuentes mezcladas"


def test_recordar_olvida_lo_que_desaloja(colector, monkeypatch):
    """La memoria está acotada: lo que sale de la cola deja de estar en el set.

    Si el set no olvidase, crecería sin límite durante meses, y un `snapshot_id`
    reutilizado tras el desalojo se descartaría como duplicado sin serlo.
    """
    monkeypatch.setattr(colector, "MAX_VISTOS", 3)
    for sid in (1, 2, 3, 4):  # el 1 sale de la cola al entrar el 4
        assert colector.recordar("x", sid) is True
    assert colector.recordar("x", 4) is False
    assert colector.recordar("x", 1) is True, "el set no olvidó lo desalojado"
    assert len(colector.VISTOS_SET["x"]) == 3


# --------------------------------------------------------------------------- #
# Volcado y reprocesado
# --------------------------------------------------------------------------- #
def test_flush_guarda_la_geometria_una_vez_por_tramo(tmp_path, colector, fix):
    """La geometría es estática: va a `reference/` una vez y sale de la serie."""
    df = sources.parse("trafico_estado", fix["trafico_estado"], T0)
    colector.BUFFER["trafico_estado"] = [df, df.copy()]  # dos sondeos, mismos tramos
    colector.flush(tmp_path, "trafico_estado")

    ref = pd.read_parquet(tmp_path / "reference" / "trafico_estado_geometria.parquet")
    assert ref["idtramo"].is_unique, "tramos repetidos en la referencia"
    assert len(ref) == df["idtramo"].nunique()

    (parte,) = list((tmp_path / "curated").rglob("*.parquet"))
    curado = pd.read_parquet(parte)
    assert "geom_wkt" not in curado.columns
    assert len(curado) == 2 * len(df)


@pytest.fixture
def crudo_de_dos_dias(tmp_path, fix) -> Path:
    """Dos días de crudo de tráfico con un payload que no parsea en medio."""
    bueno = fix["trafico_estado"]
    roto = {"features": [{"attributes": {"x": 1}}]}
    sources.append_raw(
        tmp_path, "trafico_estado", bueno, pd.Timestamp("2026-08-16T10:00:00Z")
    )
    sources.append_raw(
        tmp_path, "trafico_estado", roto, pd.Timestamp("2026-08-16T10:05:00Z")
    )
    sources.append_raw(
        tmp_path, "trafico_estado", bueno, pd.Timestamp("2026-08-17T10:00:00Z")
    )
    return tmp_path


def test_reprocesar_reconstruye_todos_los_dias(crudo_de_dos_dias, fix):
    r = reprocesar.reprocesar(crudo_de_dos_dias, "trafico_estado", dry=False)
    n = len(sources.parse("trafico_estado", fix["trafico_estado"], T0))

    assert r["dias"] == 2 and r["payloads"] == 3 and r["filas"] == 2 * n, r
    dias = sorted(
        p.name
        for p in (crudo_de_dos_dias / "curated" / "source=trafico_estado").iterdir()
    )
    assert dias == ["date=2026-08-16", "date=2026-08-17"]


def test_reprocesar_cuenta_los_payloads_que_no_parsean(crudo_de_dos_dias):
    """Un payload que no parsea se salta, pero se cuenta: si no, no se ve."""
    r = reprocesar.reprocesar(crudo_de_dos_dias, "trafico_estado", dry=True)
    assert r["errores"] == 1, r


def test_reprocesar_deja_sus_cuentas_en_un_fichero(crudo_de_dos_dias):
    """Lo que `curar` cuenta del crudo queda en `metrics/`, no solo en pantalla.

    Repetidos, sondeos completados y errores son el primer eslabón del ciclo de
    vida del dato; impresos por pantalla, el repro siguiente los pierde.
    """
    metricas = crudo_de_dos_dias / "curar.json"
    reprocesar.main(
        crudo_de_dos_dias, ["trafico_estado", "valenbisi"], dry=False, metricas=metricas
    )
    m = json.loads(metricas.read_text(encoding="utf-8"))

    assert m["trafico_estado"]["payloads"] == 3, m
    assert m["trafico_estado"]["errores"] == 1, m
    assert m["valenbisi"]["estado"] == "sin crudo", m


def _sondeo(fuente: str, base: dict, k: int) -> dict:
    """El payload real de `fuente` como k-ésimo refresco: otra clave de sondeo."""
    p = copy.deepcopy(base)
    if fuente == "emt_buses":
        for f in p["features"]:
            f["attributes"]["gid"] += 1000 * k
    elif fuente == "renfe_cercanias":
        fecha = pd.Timestamp(p["fechaActualizacion"]) + pd.Timedelta(minutes=k)
        p["fechaActualizacion"] = fecha.isoformat()
    elif fuente == "valenbisi":
        for f in p["features"]:
            f["attributes"]["update_jcd"] += 60_000 * k
    elif fuente == "meteo_estaciones":
        for f in p["features"]:
            f["attributes"]["fecha_carg"] += 60_000 * k
    # Tráfico no publica marca de tiempo: su clave es el instante de captura y
    # el mismo payload vale como sondeo distinto.
    return p


def _curado(raiz: Path) -> pd.DataFrame:
    df = pd.concat(pd.read_parquet(f) for f in sorted(raiz.rglob("*.parquet")))
    return df.sort_values("ts_ingest_utc", kind="stable").reset_index(drop=True)


def _capturar_y_reprocesar(colector, monkeypatch, root, fuente, servidos):
    """El colector sondea `servidos` en orden; después se reprocesa su crudo.

    Devuelve el resumen de `reprocesar`, el curated que escribió el colector (que
    `reprocesar` aparta a `_curated_previo/`) y el reconstruido.
    """
    monkeypatch.setitem(
        sources.SOURCES,
        fuente,
        dataclasses.replace(sources.SOURCES[fuente], period_s=0),
    )
    # Con `period_s=0` las capturas se suceden en microsegundos, y el reloj de
    # Python 3.12 en Windows avanza a saltos de 15,6 ms: dos capturas compartían
    # instante, y tráfico, cuya clave de sondeo ES el instante, las daba por
    # repetidas. En producción median decenas de segundos. Un reloj que avanza
    # 1 ms por lectura las separa sin depender de la máquina.
    t0, tic = sources.now_utc(), itertools.count()
    monkeypatch.setattr(  # misma unidad (us) que el reloj real
        colector,
        "now_utc",
        lambda: (t0 + pd.Timedelta(milliseconds=next(tic))).as_unit(t0.unit),
    )
    cola = iter(servidos)

    def responder(request: httpx.Request) -> httpx.Response:
        payload = next(cola)
        if payload is servidos[-1]:
            colector.PARAR.set()
        return httpx.Response(200, json=payload)

    async def capturar() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(responder)) as c:
            await colector.sondear(c, fuente, root)

    asyncio.run(capturar())
    colector.flush(root, fuente)
    r = reprocesar.reprocesar(root, fuente, dry=False)
    return (
        r,
        _curado(root / "_curated_previo" / f"source={fuente}"),
        _curado(root / "curated" / f"source={fuente}"),
    )


@pytest.mark.parametrize("fuente", list(sources.SOURCES))
def test_reprocesar_reconstruye_lo_mismo_que_el_colector(
    tmp_path, colector, fix, monkeypatch, fuente
):
    """Del mismo crudo, `reprocesar` escribe el curated que escribió el colector.

    La fuente sirve a veces el mismo sondeo en varias capturas seguidas: el 27/08
    el sondeo 1664101649 de la EMT llegó en 14. El colector se queda con una. Aquí
    la repetición se intercala con otro sondeo, para no depender de que lleguen
    seguidas. `reprocesar` volvía a parsear todas y el día reconstruido daba
    un 53 % más de trayectorias (`docs/bitacora/019-reprocesar-no-deduplica-sondeos.md`).
    Comprobar que reconstruye no basta: tiene que reconstruir LO MISMO. La única
    diferencia admitida es el sondeo servido a medias, en el test siguiente.
    """
    servidos = [_sondeo(fuente, fix[fuente], k) for k in (0, 1, 0, 2)]
    esperados = 4 if fuente.startswith("trafico") else 3

    r, del_colector, reconstruido = _capturar_y_reprocesar(
        colector, monkeypatch, tmp_path, fuente, servidos
    )

    assert r["payloads"] == 4, r
    assert r["duplicados"] == colector.STATS[fuente]["dup"] == 4 - esperados, r
    assert reconstruido["ts_ingest_utc"].nunique() == esperados
    pd.testing.assert_frame_equal(reconstruido, del_colector)


def test_reprocesar_completa_el_sondeo_que_llego_a_medias(
    tmp_path, colector, fix, monkeypatch
):
    """De dos capturas del mismo sondeo, `reprocesar` se queda la del bloque entero.

    La EMT sirve a veces la tabla a medio reinsertar: los gid entran en orden, así
    que la captura parcial trae los más bajos y el mismo `snapshot_id` que el
    bloque completo, que llega en la captura siguiente. El colector guarda la
    primera y tira la buena: del 15/08 al 18/09, 1.200 sondeos y 109.063 filas que
    sólo sobreviven en el crudo. Fuera de ese sondeo, lo mismo que el colector.
    """
    completo = _sondeo("emt_buses", fix["emt_buses"], 0)
    completo["features"].sort(key=lambda f: f["attributes"]["gid"])
    parcial = copy.deepcopy(completo)
    parcial["features"] = parcial["features"][:2]
    servidos = [
        parcial,
        _sondeo("emt_buses", fix["emt_buses"], 1),
        completo,
        _sondeo("emt_buses", fix["emt_buses"], 2),
    ]
    sid = min(f["attributes"]["gid"] for f in completo["features"])
    gids = sorted(f["attributes"]["gid"] for f in completo["features"])
    assert len(gids) > 2

    r, del_colector, reconstruido = _capturar_y_reprocesar(
        colector, monkeypatch, tmp_path, "emt_buses", servidos
    )
    (fichero,) = list((tmp_path / "raw").rglob("*.ndjson.gz"))
    ts_completo = list(sources.read_raw(fichero))[2][0]

    assert r["duplicados"] == 1 and r["completados"] == 1, r
    assert (del_colector["snapshot_id"] == sid).sum() == 2, (
        "el colector ya no guarda el parcial"
    )
    a = reconstruido[reconstruido["snapshot_id"] == sid]
    assert sorted(a["gid"]) == gids, "reprocesar no se quedó el bloque entero"
    assert (a["ts_ingest_utc"] == ts_completo).all(), "filas de capturas mezcladas"
    pd.testing.assert_frame_equal(
        reconstruido[reconstruido["snapshot_id"] != sid].reset_index(drop=True),
        del_colector[del_colector["snapshot_id"] != sid].reset_index(drop=True),
    )


# --------------------------------------------------------------------------- #
# Elegir capturas en memoria (la demo en vivo lee el crudo que el colector amplía)
# --------------------------------------------------------------------------- #
def _crudo_emt(raiz: Path, fix: dict, capturas: list[tuple[str, dict]]) -> Path:
    """Escribe en `raiz` un crudo de la EMT: (instante ISO, payload) en orden."""
    for ts, payload in capturas:
        sources.append_raw(raiz, "emt_buses", payload, pd.Timestamp(ts))
    (fichero,) = list((raiz / "raw").rglob("*.ndjson.gz"))
    return fichero


def test_elegir_capturas_tolera_la_cola_a_medias(tmp_path, fix):
    """El colector está escribiendo: el último miembro gzip llega cortado."""
    f = _crudo_emt(
        tmp_path,
        fix,
        [
            (
                f"2026-11-10T10:00:{15 * k:02d}Z",
                _sondeo("emt_buses", fix["emt_buses"], k),
            )
            for k in range(3)
        ],
    )
    completo = f.stat().st_size
    sources.append_raw(
        tmp_path,
        "emt_buses",
        _sondeo("emt_buses", fix["emt_buses"], 3),
        pd.Timestamp("2026-11-10T10:00:45Z"),
    )
    # Se corta el cuarto miembro a la mitad.
    f.write_bytes(f.read_bytes()[: completo + (f.stat().st_size - completo) // 2])

    c = reprocesar.elegir_capturas([f], "emt_buses", tolerar_cola=True)

    assert len(c.elegidos) == 3
    assert c.ultimo_ok_utc == pd.Timestamp("2026-11-10T10:00:30Z")


def test_elegir_capturas_salta_un_miembro_corrupto_a_mitad_de_fichero(tmp_path, fix):
    """El colector murió a la fuerza a media escritura y al volver siguió añadiendo:
    el miembro cortado no está al final. No es la cola: se salta, se cuenta y se
    sigue leyendo, con o sin tolerancia (trampa 023)."""
    f = _crudo_emt(
        tmp_path,
        fix,
        [
            (
                f"2026-11-10T10:00:{10 * k:02d}Z",
                _sondeo("emt_buses", fix["emt_buses"], k),
            )
            for k in range(2)
        ],
    )
    bueno = f.stat().st_size
    for k in (2, 3, 4):
        sources.append_raw(
            tmp_path,
            "emt_buses",
            _sondeo("emt_buses", fix["emt_buses"], k),
            pd.Timestamp(f"2026-11-10T10:00:{10 * k:02d}Z"),
        )
        if k == 2:  # el tercero queda cortado y el colector sigue añadiendo
            f.write_bytes(f.read_bytes()[: bueno + (f.stat().st_size - bueno) // 2])

    for tolerar_cola in (True, False):
        c = reprocesar.elegir_capturas([f], "emt_buses", tolerar_cola=tolerar_cola)

        assert len(c.elegidos) == 4
        assert c.ultimo_ok_utc == pd.Timestamp("2026-11-10T10:00:40Z")
        assert c.danos == {"cortados": 1}


def test_sin_tolerar_la_cola_a_medias_falla(tmp_path, fix):
    f = _crudo_emt(
        tmp_path,
        fix,
        [
            (
                f"2026-11-10T10:00:{15 * k:02d}Z",
                _sondeo("emt_buses", fix["emt_buses"], k),
            )
            for k in range(4)
        ],
    )
    entero = f.read_bytes()
    f.write_bytes(entero[: len(entero) - 40])

    with pytest.raises((EOFError, gzip.BadGzipFile, json.JSONDecodeError)):
        reprocesar.elegir_capturas([f], "emt_buses")


def test_el_error_posterior_al_ultimo_ok_se_informa(tmp_path, fix):
    f = _crudo_emt(
        tmp_path,
        fix,
        [
            ("2026-11-10T10:00:00Z", fix["emt_buses"]),
            ("2026-11-10T10:00:30Z", {"error": {"code": 500}}),
        ],
    )

    c = reprocesar.elegir_capturas([f], "emt_buses")

    assert c.ultimo_ok_utc == pd.Timestamp("2026-11-10T10:00:00Z")
    assert c.ultimo_error[0] == pd.Timestamp("2026-11-10T10:00:30Z")
    assert "500" in c.ultimo_error[1]
    assert len(c.elegidos) == 1, "un payload de error no es un sondeo (trampa 018)"


def test_un_ok_despues_del_error_lo_borra(tmp_path, fix):
    f = _crudo_emt(
        tmp_path,
        fix,
        [
            ("2026-11-10T10:00:00Z", {"error": {"code": 500}}),
            ("2026-11-10T10:00:30Z", fix["emt_buses"]),
        ],
    )

    c = reprocesar.elegir_capturas([f], "emt_buses")

    assert c.ultimo_error is None
    assert c.ultimo_ok_utc == pd.Timestamp("2026-11-10T10:00:30Z")


# --------------------------------------------------------------------------- #
# GTFS estático
# --------------------------------------------------------------------------- #
URL_GTFS = "https://opendata.vlci.valencia.es/x/download/google_transit2026-10-04.zip"


def _zip(**ficheros: str) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for nombre, texto in ficheros.items():
            z.writestr(nombre, texto)
    return buf.getvalue()


def test_cada_version_del_gtfs_se_guarda_una_vez_y_fuera_del_etiquetado(tmp_path):
    """La EMT republica el GTFS casi a diario y no guarda histórico (bitácora 042).

    Cada versión nueva se guarda una vez, por sha1, en el crudo. Nunca en el
    directorio del que el etiquetado elige horario: una versión posterior puede
    reescribir días ya etiquetados y se revisa antes de usarla.
    """
    v1 = _zip(**{"stop_times.txt": "trip_id\nA\n"})
    v2 = _zip(**{"stop_times.txt": "trip_id\nB\n"})
    p1 = sources.guardar_gtfs(tmp_path, v1, URL_GTFS, T0, "2026-10-05T19:36:23")
    assert p1 is not None and p1.read_bytes() == v1
    assert p1.name.endswith("_google_transit2026-10-04.zip")
    assert (
        sources.guardar_gtfs(tmp_path, v1, URL_GTFS, T0 + pd.Timedelta(hours=6)) is None
    )
    p2 = sources.guardar_gtfs(tmp_path, v2, URL_GTFS, T0 + pd.Timedelta(days=1))
    assert p2 is not None and "date=2026-08-17" in str(p2)

    assert len(list(tmp_path.rglob("*.zip"))) == 2
    assert gtfs.versiones(tmp_path / "raw" / "gtfs") == []
    capturas = [
        json.loads(x)
        for f in sorted(tmp_path.rglob("capturas.ndjson"))
        for x in f.read_text(encoding="utf-8").splitlines()
    ]
    assert [c["sha1"][:12] for c in capturas] == [p1.name[:12], p2.name[:12]]
    assert capturas[0]["last_modified"] == "2026-10-05T19:36:23"


@pytest.mark.parametrize(
    "contenido",
    [b"<html>en mantenimiento</html>", _zip(**{"routes.txt": "route_id\n1\n"})],
    ids=["no_es_zip", "zip_sin_horario"],
)
def test_lo_que_no_es_un_gtfs_no_se_guarda(tmp_path, contenido):
    with pytest.raises(ValueError):
        sources.guardar_gtfs(tmp_path, contenido, URL_GTFS, T0)
    assert not list(tmp_path.rglob("*.zip"))


PAQUETE_VLCI = {
    "result": {
        "resources": [{"format": "ZIP", "url": URL_GTFS, "last_modified": "2026-10-05"}]
    }
}


def _una_vuelta_gtfs(colector, root, responder) -> None:
    """Una sola vuelta de `capturar_gtfs` contra un servidor simulado."""

    async def vuelta() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(responder)) as c:
            await colector.capturar_gtfs(c, root)

    asyncio.run(vuelta())


def test_el_colector_guarda_el_gtfs_que_anuncia_vlci(tmp_path, colector):
    """`package_show` da la URL del zip del día; el colector lo baja y lo guarda."""
    gtfs_zip = _zip(**{"stop_times.txt": "trip_id\nA\n"})

    def responder(request: httpx.Request) -> httpx.Response:
        if "package_show" in str(request.url):
            return httpx.Response(200, json=PAQUETE_VLCI)
        colector.PARAR.set()  # una sola vuelta del bucle
        return httpx.Response(200, content=gtfs_zip)

    _una_vuelta_gtfs(colector, tmp_path, responder)

    (guardado,) = list((tmp_path / "raw").rglob("*.zip"))
    assert guardado.read_bytes() == gtfs_zip
    assert colector.STATS[sources.GTFS_FUENTE]["ok"] == 1


def test_una_comprobacion_sin_version_nueva_fecha_la_vida_del_gtfs(
    tmp_path, colector, monkeypatch
):
    """La EMT ha pasado 32 días sin publicar (issue #6). Un `dup` ha bajado el
    zip entero y lo ha comparado por sha1: si hubiera versión nueva, estaría
    guardada. Es la prueba de que la captura sigue viva."""
    gtfs_zip = _zip(**{"stop_times.txt": "trip_id\nA\n"})
    sources.guardar_gtfs(tmp_path, gtfs_zip, URL_GTFS, T0)
    ahora = T0 + pd.Timedelta(hours=6)
    monkeypatch.setattr(colector, "now_utc", lambda: ahora)

    def responder(request: httpx.Request) -> httpx.Response:
        if "package_show" in str(request.url):
            return httpx.Response(200, json=PAQUETE_VLCI)
        colector.PARAR.set()
        return httpx.Response(200, content=gtfs_zip)

    _una_vuelta_gtfs(colector, tmp_path, responder)

    st = colector.STATS[sources.GTFS_FUENTE]
    assert (st["ok"], st["dup"], st["ultimo_ok"]) == (0, 1, None)
    assert st["ultima_comprobacion"] == ahora
    colector.escribir_latido(tmp_path)
    latido = json.loads((tmp_path / "_status.json").read_text(encoding="utf-8"))
    assert (
        latido["fuentes"][sources.GTFS_FUENTE]["ultima_comprobacion"]
        == ahora.isoformat()
    )


def test_una_comprobacion_que_falla_no_fecha_la_vida_del_gtfs(tmp_path, colector):
    """Una tarea que falla en cada intento sube `err` y nada más: si el intento
    fallido fechara la comprobación, `--status` la daría por viva."""

    def responder(request: httpx.Request) -> httpx.Response:
        colector.PARAR.set()
        return httpx.Response(503)

    _una_vuelta_gtfs(colector, tmp_path, responder)

    st = colector.STATS[sources.GTFS_FUENTE]
    assert st["err"] == 1
    assert st["ultima_comprobacion"] is None


# --------------------------------------------------------------------------- #
# Latido: lo que dice `collect --status` (issue #1)
# --------------------------------------------------------------------------- #
DIA = pd.Timestamp("2026-10-21T08:00:00Z")  # 10:00 en València
NOCHE = pd.Timestamp("2026-10-21T01:00:00Z")  # 03:00


def _status(
    colector,
    monkeypatch,
    root,
    ahora,
    latido_hace_s=30,
    gtfs_comprobado_hace=pd.Timedelta(seconds=10),
    arrancado_hace=pd.Timedelta(days=1),
    **ultimo_ok,
):
    """Escribe el latido con el propio colector y da el código de `--status` en `ahora`.

    Cada fuente tuvo su último sondeo bueno hace 10 s, salvo las de `ultimo_ok`.
    El GTFS no ha sacado versión nueva desde el arranque (hace `arrancado_hace`,
    un día por defecto), que es
    lo normal (la EMT ha pasado hasta 32 días sin publicar), pero se comprobó
    hace 10 s. Con `gtfs_comprobado_hace=None` no se escribe la clave, como en
    un latido viejo.
    """
    monkeypatch.setattr(colector, "INICIO", ahora - arrancado_hace)
    for k in sources.SOURCES:
        colector.STATS[k].update(ok=1, ultimo_ok=ahora - pd.Timedelta(seconds=10))
    colector.STATS[sources.GTFS_FUENTE]["dup"] = 4
    if gtfs_comprobado_hace is not None:
        colector.STATS[sources.GTFS_FUENTE]["ultima_comprobacion"] = (
            ahora - gtfs_comprobado_hace
        )
    for k, t in ultimo_ok.items():
        colector.STATS[k]["ultimo_ok"] = t
    monkeypatch.setattr(
        colector, "now_utc", lambda: ahora - pd.Timedelta(seconds=latido_hace_s)
    )
    colector.escribir_latido(root)
    monkeypatch.setattr(colector, "now_utc", lambda: ahora)
    return colector.mostrar_estado(root)


def test_status_no_dice_vivo_con_el_latido_al_dia_y_una_fuente_callada(
    tmp_path, colector, monkeypatch, capsys
):
    """Del 10 al 14/09 las cuatro capas del geoportal pasaron 103,7 h sin un
    sondeo bueno y `--status` decía VIVO: miraba solo el latido (bitácora 021).
    """
    codigo = _status(
        colector, monkeypatch, tmp_path, DIA, emt_buses=DIA - pd.Timedelta(hours=5)
    )

    salida = capsys.readouterr().out
    assert codigo == 3
    assert "VIVO" not in salida
    assert "emt_buses" in salida.split("\n")[1]  # la línea del diagnóstico


@pytest.mark.parametrize(
    ("ahora", "esperado"),
    [
        (NOCHE, 0),
        (DIA, 3),
        (pd.Timestamp("2026-10-20T23:30:00Z"), 0),  # 01:30, las 23 en UTC
        (pd.Timestamp("2026-10-21T05:30:00Z"), 3),  # 07:30, las 5 en UTC
    ],
    ids=[
        "a-las-3-vivo",
        "a-las-10-caida",
        "a-la-1-y-media-vivo",
        "a-las-7-y-media-caida",
    ],
)
def test_renfe_callada_de_madrugada_no_es_una_caida(
    tmp_path, colector, monkeypatch, ahora, esperado
):
    """La misma hora de silencio, a cuatro horas del día.

    Sin trenes del núcleo 40 `parse_renfe` da vacío, y cada noche Renfe calla
    hasta 5 h 59 min: nunca desde antes de las 23:44 ni hasta después de las
    05:48. Una tolerancia de N periodos avisaría todas las noches; una de ocho
    horas a todas horas taparía una caída de día. La madrugada es la de
    València, no la de UTC: los dos últimos casos caen en lados distintos según
    el reloj (trampa 002).
    """
    codigo = _status(
        colector,
        monkeypatch,
        tmp_path,
        ahora,
        renfe_cercanias=ahora - pd.Timedelta(hours=1),
    )

    assert codigo == esperado


@pytest.mark.parametrize(
    ("fuente", "ahora", "silencio_min"),
    [
        ("emt_buses", pd.Timestamp("2026-09-08T03:17:31Z"), 17.2),
        ("trafico_estado", DIA, 15.3),
        ("trafico_intensidad", DIA, 45.3),
        ("valenbisi", DIA, 15.3),
        ("renfe_cercanias", pd.Timestamp("2026-10-01T21:08:12Z"), 20.3),
        ("renfe_cercanias", pd.Timestamp("2026-08-27T03:48:46Z"), 358.7),
        # 10 min medidos con sondeo cada 2 min el 06-07/11; con sondeo cada 5 min
        # son hasta 15. Provisional (S4).
        ("meteo_estaciones", DIA, 15.0),
    ],
    ids=[
        "emt-a-las-5",
        "192-un-fallo",
        "188-un-fallo",
        "valenbisi-un-fallo",
        "renfe-de-dia",
        "renfe-de-noche",
        "meteo-entre-lecturas",
    ],
)
def test_el_silencio_legitimo_mas_largo_medido_no_es_una_caida(
    tmp_path, colector, monkeypatch, fuente, ahora, silencio_min
):
    """Los silencios más largos del 15/08 al 20/10 con la fuente contestando,
    o tras un fallo aislado y su retroceso: lo que una tolerancia de N periodos
    daría por caída cada día. Cada uno, a la hora local en que se midió.
    """
    silencio = pd.Timedelta(minutes=silencio_min)

    assert (
        _status(colector, monkeypatch, tmp_path, ahora, **{fuente: ahora - silencio})
        == 0
    )


def test_el_colector_parado_no_se_tapa_con_una_fuente_callada(
    tmp_path, colector, monkeypatch
):
    """Sin latido el diagnóstico es PARADO aunque además calle una fuente: lo
    primero que hay que saber es que el proceso no corre."""
    codigo = _status(
        colector,
        monkeypatch,
        tmp_path,
        DIA,
        latido_hace_s=600,
        emt_buses=DIA - pd.Timedelta(hours=5),
    )

    assert codigo == 2


@pytest.mark.parametrize("fuente", ["emt_buses", "meteo_estaciones"])
def test_la_fuente_que_arranca_devolviendo_errores_sale_caida(
    tmp_path, colector, monkeypatch, fuente
):
    """Un `{"error": …}` del geoportal no mueve ningún contador (trampa 018).

    Si el colector arranca con el geoportal así, la fuente tiene que estar en el
    latido desde el primer sondeo y contar callada desde el arranque; si no, no
    hay nada que juzgar y `--status` dice VIVO.
    """
    monkeypatch.setattr(colector, "INICIO", collect.now_utc() - pd.Timedelta(hours=1))

    def responder(request: httpx.Request) -> httpx.Response:
        colector.PARAR.set()  # una sola vuelta del bucle
        error = {"code": 400, "message": "Failed to execute query."}
        return httpx.Response(200, json={"error": error})

    async def una_vuelta() -> None:
        async with httpx.AsyncClient(transport=httpx.MockTransport(responder)) as c:
            await colector.sondear(c, fuente, tmp_path)

    asyncio.run(una_vuelta())
    colector.escribir_latido(tmp_path)

    assert colector.mostrar_estado(tmp_path) == 3


@pytest.mark.parametrize(
    ("comprobado_hace", "arrancado_hace", "esperado"),
    [
        (pd.Timedelta(minutes=10), pd.Timedelta(days=1), 0),
        (pd.Timedelta(hours=7), pd.Timedelta(days=1), 0),
        (pd.Timedelta(hours=13), pd.Timedelta(days=1), 3),
        (None, pd.Timedelta(days=1), 3),
        (None, pd.Timedelta(hours=1), 0),
    ],
    ids=[
        "comprobado-hace-10-min",
        "un-fallo-y-su-reintento",
        "dos-periodos-sin-comprobar",
        "nunca-desde-el-arranque",
        "recien-arrancado-sin-comprobar",
    ],
)
def test_gtfs_se_juzga_por_su_ultima_comprobacion(
    tmp_path, colector, monkeypatch, capsys, comprobado_hace, arrancado_hace, esperado
):
    """Sin versión nueva en 32 días (01/08 → 02/09) la captura puede estar
    sana. Lo que no puede es pasar dos periodos sin terminar una comprobación:
    un fallo y su reintento a la media hora ya pasan de uno. Tras cada reinicio
    la primera comprobación tarda: con una hora de arranque, sin comprobar,
    sigue vivo."""
    codigo = _status(
        colector,
        monkeypatch,
        tmp_path,
        DIA,
        gtfs_comprobado_hace=comprobado_hace,
        arrancado_hace=arrancado_hace,
        **{sources.GTFS_FUENTE: DIA - pd.Timedelta(days=32)},
    )
    assert codigo == esperado
    if esperado:
        assert sources.GTFS_FUENTE in capsys.readouterr().out.split("\n")[1]


def test_la_columna_del_ultimo_ok_no_hace_pasar_el_arranque_por_un_ok(
    tmp_path, colector, monkeypatch, capsys
):
    """09/11 en la Pi: `gtfs_emt` con 0 versiones y 1 comprobación, y la
    columna «último ok» decía «hace 11 min», que era la edad del arranque."""
    codigo = _status(
        colector,
        monkeypatch,
        tmp_path,
        DIA,
        gtfs_comprobado_hace=pd.Timedelta(minutes=11),
        **{sources.GTFS_FUENTE: None},
    )
    (linea,) = [
        x
        for x in capsys.readouterr().out.splitlines()
        if x.strip().startswith(sources.GTFS_FUENTE)
    ]
    assert codigo == 0
    assert "ninguno · comprobado hace 11 min" in linea
